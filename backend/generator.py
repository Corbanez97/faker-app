import pandas as pd
from faker import Faker
import random
from typing import List, Dict, Any
from .models import SchemaConfig, TableConfig, ColumnConfig, RelationshipConfig

class DataGenerator:
    def __init__(self, schema: SchemaConfig, locale: str = 'en_US', seed: int = None, dimension_tables: Dict[str, pd.DataFrame] = None):
        self.schema = schema
        self.fake = Faker(locale)
        self.dimension_tables = dimension_tables or {}
        if seed:
            Faker.seed(seed)
            random.seed(seed)
        self.generated_data: Dict[str, pd.DataFrame] = {}

    def generate(self) -> Dict[str, pd.DataFrame]:
        # Determine generation order based on relationships
        ordered_tables = self._get_generation_order()
        
        for table_config in ordered_tables:
            self.generated_data[table_config.name] = self._generate_table(table_config)
            
        return self.generated_data

    def _get_generation_order(self) -> List[TableConfig]:
        # Simple topological sort or just find tables without dependencies first
        # For now, let's just stick to the order defined, but we might need to improve this
        # if the user defines child tables before parent tables.
        
        # Build dependency graph
        dependencies = {t.name: set() for t in self.schema.tables}
        for rel in self.schema.relationships:
            dependencies[rel.source_table].add(rel.target_table) # source depends on target (Foreign Key)

        # Basic topological sort
        ordered = []
        visited = set()
        
        def visit(table_name):
            if table_name in visited:
                return
            for dep in dependencies.get(table_name, []):
                visit(dep)
            visited.add(table_name)
            # Find the config object
            config = next((t for t in self.schema.tables if t.name == table_name), None)
            if config:
                ordered.append(config)

        for table in self.schema.tables:
            visit(table.name)
            
        return ordered

    def _generate_table(self, table_config: TableConfig) -> pd.DataFrame:
        data = {}
        for col_config in table_config.columns:
            data[col_config.name] = self._generate_column(col_config, table_config.rows)
            
        return pd.DataFrame(data)

    def _generate_column(self, col_config: ColumnConfig, rows: int) -> List[Any]:
        # check if this column is a foreign key source
        rel = next((r for r in self.schema.relationships 
                    if r.source_table == self._current_table_name() and r.source_column == col_config.name), None)
        
        if rel:
            return self._generate_foreign_key(rel, rows, col_config.null_percentage)

        values = []
        
        # Handle distributions for options
        if col_config.options:
            weights = None
            if col_config.distribution:
                weights = [float(w) for w in col_config.distribution.split(':')]
            
            values = random.choices(col_config.options, weights=weights, k=rows)
        
        else:
            # Basic Faker types
            for _ in range(rows):
                val = self._generate_value(col_config)
                values.append(val)

        # Handle Nulls
        if col_config.null_percentage > 0:
            null_count = int(rows * (col_config.null_percentage / 100))
            indices = random.sample(range(rows), null_count)
            for i in indices:
                values[i] = None
        
        return values

    def _current_table_name(self):
        # Helper to find which table we are currently generating
        # This is a bit hacky, better to pass table name to _generate_column
        # But for now let's just use the loop in _generate_table to pass it.
        pass

    def _generate_value(self, col_config: ColumnConfig):
        if col_config.type == 'name':
            return self.fake.name()
        elif col_config.type == 'email':
            return self.fake.email()
        elif col_config.type == 'address':
            return self.fake.address()
        elif col_config.type == 'integer':
            min_v = col_config.min_value if col_config.min_value is not None else 0
            max_v = col_config.max_value if col_config.max_value is not None else 100
            return self.fake.random_int(min=int(min_v), max=int(max_v))
        elif col_config.type == 'date':
            return self.fake.date()
        elif col_config.type == 'uuid':
            return self.fake.uuid4()
        elif col_config.type == 'dimension':
            if col_config.dimension_table and col_config.dimension_column:
                df = self.dimension_tables.get(col_config.dimension_table)
                if df is not None and col_config.dimension_column in df.columns:
                    # Randomly sample one value
                    return df[col_config.dimension_column].sample(n=1).iloc[0]
                else:
                     return None # Handle missing table/column gracefully
            return None
        else:
             try:
                return getattr(self.fake, col_config.type)()
             except AttributeError:
                return None

    def _generate_id_column(self, col_config: ColumnConfig, rows: int) -> List[int]:
        start_value = int(col_config.min_value) if col_config.min_value is not None else 1
        return list(range(start_value, start_value + rows))

    def _generate_foreign_key(self, rel: RelationshipConfig, rows: int, null_percentage: int) -> List[Any]:
        target_df = self.generated_data.get(rel.target_table)
        if target_df is None or rel.target_column not in target_df.columns:
            # Fallback if target not generated yet (should contain logic to prevent this via sort)
            return [None] * rows
        
        possible_values = target_df[rel.target_column].tolist()
        values = random.choices(possible_values, k=rows)

        # Handle Nulls for FK
        if null_percentage > 0:
            null_count = int(rows * (null_percentage / 100))
            indices = random.sample(range(rows), null_count)
            for i in indices:
                values[i] = None
        
        return values

    # Redefining _generate_table to pass table name correctly to column generation
    def _generate_table(self, table_config: TableConfig) -> pd.DataFrame:
        data = {}
        for col_config in table_config.columns:
            data[col_config.name] = self._generate_column_with_table_context(col_config, table_config.rows, table_config.name)
        return pd.DataFrame(data)

    def _generate_column_with_table_context(self, col_config: ColumnConfig, rows: int, table_name: str) -> List[Any]:
        # check if this column is a foreign key source
        rel = next((r for r in self.schema.relationships 
                    if r.source_table == table_name and r.source_column == col_config.name), None)
        
        if rel:
            return self._generate_foreign_key(rel, rows, col_config.null_percentage)

        if col_config.type == 'id':
            return self._generate_id_column(col_config, rows)

        values = []
        
        # Handle distributions for options
        if col_config.options:
            weights = None
            if col_config.distribution:
                weights = [float(w) for w in col_config.distribution.split(':')]
            
            values = random.choices(col_config.options, weights=weights, k=rows)
        
        else:
            # Basic Faker types
            for _ in range(rows):
                val = self._generate_value(col_config)
                values.append(val)

        # Handle Nulls
        if col_config.null_percentage > 0:
            null_count = int(rows * (col_config.null_percentage / 100))
            indices = random.sample(range(rows), null_count)
            for i in indices:
                values[i] = None
        
        return values
