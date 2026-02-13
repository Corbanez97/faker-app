import pytest
import pandas as pd
from backend.models import SchemaConfig, TableConfig, ColumnConfig, RelationshipConfig
from backend.generator import DataGenerator

def test_simple_table_generation():
    schema = SchemaConfig(tables=[
        TableConfig(name="users", rows=10, columns=[
            ColumnConfig(name="id", type="uuid"),
            ColumnConfig(name="name", type="name"),
            ColumnConfig(name="age", type="integer", min_value=18, max_value=99)
        ])
    ])
    
    generator = DataGenerator(schema, seed=42)
    data = generator.generate()
    
    assert "users" in data
    df = data["users"]
    assert len(df) == 10
    assert "id" in df.columns
    assert "name" in df.columns
    assert "age" in df.columns
    assert df["age"].min() >= 18
    assert df["age"].max() <= 99

def test_distribution_generation():
    rows = 1000
    schema = SchemaConfig(tables=[
        TableConfig(name="survey", rows=rows, columns=[
            ColumnConfig(name="choice", type="select", options=["A", "B"], distribution="1:3")
        ])
    ])
    
    generator = DataGenerator(schema, seed=42)
    data = generator.generate()
    df = data["survey"]
    
    counts = df["choice"].value_counts()
    # A should be roughly 250, B should be roughly 750
    # Allow some margin of error
    assert 200 < counts["A"] < 300
    assert 700 < counts["B"] < 800

def test_foreign_key_relationship():
    schema = SchemaConfig(
        tables=[
            TableConfig(name="users", rows=10, columns=[
                ColumnConfig(name="user_id", type="uuid", is_unique=True)
            ]),
            TableConfig(name="orders", rows=20, columns=[
                ColumnConfig(name="order_id", type="uuid"),
                ColumnConfig(name="user_id", type="uuid") # This will be the FK
            ])
        ],
        relationships=[
            RelationshipConfig(source_table="orders", source_column="user_id", 
                               target_table="users", target_column="user_id")
        ]
    )
    
    generator = DataGenerator(schema, seed=42)
    data = generator.generate()
    
    users_df = data["users"]
    orders_df = data["orders"]
    
    # Check that every user_id in orders exists in users (except random nulls if configured, but here null is 0%)
    valid_ids = set(users_df["user_id"])
    for uid in orders_df["user_id"]:
        assert uid in valid_ids

def test_null_percentage():
    rows = 100
    schema = SchemaConfig(tables=[
        TableConfig(name="data", rows=rows, columns=[
            ColumnConfig(name="value", type="integer", null_percentage=50)
        ])
    ])
    
    generator = DataGenerator(schema, seed=42)
    data = generator.generate()
    df = data["data"]
    
    null_count = df["value"].isnull().sum()
    assert 40 <= null_count <= 60
