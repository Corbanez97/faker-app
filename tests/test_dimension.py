import pytest
import pandas as pd
from backend.models import SchemaConfig, TableConfig, ColumnConfig
from backend.generator import DataGenerator

def test_dimension_table_sampling():
    # Create a dummy dimension table
    dim_data = {
        "product_id": [101, 102, 103],
        "product_name": ["Widget A", "Widget B", "Widget C"]
    }
    dim_df = pd.DataFrame(dim_data)
    dimension_tables = {"products": dim_df}

    # Configure schema to use dimension table
    schema = SchemaConfig(tables=[
        TableConfig(name="sales", rows=100, columns=[
            ColumnConfig(name="sale_id", type="uuid"),
            ColumnConfig(
                name="sold_item", 
                type="dimension", 
                dimension_table="products", 
                dimension_column="product_name"
            )
        ])
    ])

    generator = DataGenerator(schema, seed=42, dimension_tables=dimension_tables)
    data = generator.generate()

    df = data["sales"]
    assert len(df) == 100
    assert "sold_item" in df.columns
    
    # Verify all values in sold_item come from the dimension table
    valid_products = set(dim_df["product_name"])
    for item in df["sold_item"]:
        assert item in valid_products

def test_missing_dimension_table():
    # Configure schema to use non-existent dimension table
    schema = SchemaConfig(tables=[
        TableConfig(name="sales", rows=10, columns=[
            ColumnConfig(
                name="sold_item", 
                type="dimension", 
                dimension_table="missing_table", 
                dimension_column="product_name"
            )
        ])
    ])

    generator = DataGenerator(schema, seed=42, dimension_tables={})
    data = generator.generate()

    df = data["sales"]
    # Should handle gracefully (produce None)
    assert df["sold_item"].isnull().all()

def test_missing_dimension_column():
    dim_df = pd.DataFrame({"col_a": [1, 2]})
    dimension_tables = {"my_table": dim_df}

    schema = SchemaConfig(tables=[
        TableConfig(name="test", rows=10, columns=[
            ColumnConfig(
                name="val", 
                type="dimension", 
                dimension_table="my_table", 
                dimension_column="col_b" # Does not exist
            )
        ])
    ])
    
    generator = DataGenerator(schema, seed=42, dimension_tables=dimension_tables)
    data = generator.generate()
    
    assert data["test"]["val"].isnull().all()
