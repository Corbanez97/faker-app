from typing import List, Optional, Union, Dict, Any
from pydantic import BaseModel, Field, field_validator

class ColumnConfig(BaseModel):
    name: str
    type: str  # e.g., 'name', 'address', 'email', 'integer', 'date', 'select'
    
    # Configuration for specific types
    options: Optional[List[str]] = None  # For 'select' type
    distribution: Optional[str] = None  # e.g., "1:2:1" for options
    min_value: Optional[Union[int, float]] = None
    max_value: Optional[Union[int, float]] = None
    
    # Dimension configuration
    dimension_table: Optional[str] = None
    dimension_column: Optional[str] = None
    
    # General configuration
    null_percentage: int = Field(default=0, ge=0, le=100)
    is_unique: bool = False

    @field_validator('distribution')
    def validate_distribution(cls, v, values):
        if v and 'options' in values.data and values.data['options']:
            weights = v.split(':')
            if len(weights) != len(values.data['options']):
                raise ValueError("Distribution weights must match number of options")
            try:
                [float(w) for w in weights]
            except ValueError:
                raise ValueError("Distribution weights must be numbers")
        return v

class TableConfig(BaseModel):
    name: str
    rows: int = Field(default=10, ge=1)
    columns: List[ColumnConfig] = []

class RelationshipConfig(BaseModel):
    source_table: str
    source_column: str
    target_table: str
    target_column: str

class SchemaConfig(BaseModel):
    tables: List[TableConfig] = []
    relationships: List[RelationshipConfig] = []
