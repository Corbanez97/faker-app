import streamlit as st
import pandas as pd
from backend.models import SchemaConfig, TableConfig, ColumnConfig, RelationshipConfig
from backend.generator import DataGenerator
import io
import zipfile

# Page Configuration
st.set_page_config(
    page_title="Faker Data Generator",
    page_icon="🎲",
    layout="wide"
)

# Initialize Session State
if 'schema_config' not in st.session_state:
    st.session_state.schema_config = SchemaConfig()

if 'dimension_tables' not in st.session_state:
    st.session_state.dimension_tables = {}

def main():
    st.title("🎲 Faker Data Generator")
    st.markdown("Generate complex synthetic data with relationships and distributions.")

    # Sidebar
    st.sidebar.header("Global Settings")
    locale = st.sidebar.selectbox("Locale", ["en_US", "pt_BR", "es_ES", "fr_FR", "de_DE"], index=0)
    seed = st.sidebar.number_input("Random Seed", min_value=0, value=42, step=1)

    # Tabs
    tab1, tab2, tab3, tab4 = st.tabs(["Tables & Columns", "Relationships", "Dimension Tables", "Generate & Download"])

    with tab1:
        render_tables_tab()

    with tab2:
        render_relationships_tab()

    with tab3:
        render_dimension_tab()

    with tab4:
        render_generate_tab(locale, seed)

def render_tables_tab():
    st.header("Configure Tables")
    
    # Add new table
    with st.expander("Add New Table", expanded=False):
        new_table_name = st.text_input("Table Name")
        new_table_rows = st.number_input("Number of Rows", min_value=1, value=100)
        if st.button("Add Table"):
            if new_table_name:
                if any(t.name == new_table_name for t in st.session_state.schema_config.tables):
                    st.error("Table name already exists.")
                else:
                    st.session_state.schema_config.tables.append(TableConfig(name=new_table_name, rows=new_table_rows))
                    st.success(f"Table '{new_table_name}' added.")
                    st.rerun()
            else:
                st.warning("Please enter a table name.")

    # List tables
    if not st.session_state.schema_config.tables:
        st.info("No tables configured. Add one to get started.")
        return

    for table_idx, table in enumerate(st.session_state.schema_config.tables):
        with st.container(border=True):
            col1, col2 = st.columns([4, 1])
            with col1:
                st.subheader(f"{table.name} ({table.rows} rows)")
            with col2:
                if st.button("Delete Table", key=f"del_table_{table_idx}"):
                    st.session_state.schema_config.tables.pop(table_idx)
                    st.rerun()
            
            # Columns configuration
            st.markdown("#### Columns")
            
            # Add Column
            with st.expander("Add Column", expanded=False):
                c_name = st.text_input("Name", key=f"new_col_name_{table_idx}")
                c_type = st.selectbox("Type", ["name", "email", "address", "integer", "id", "date", "uuid", "select", "dimension"], key=f"new_col_type_{table_idx}")
                
                if st.button("Add Column", key=f"add_col_btn_{table_idx}"):
                    if c_name:
                         if any(c.name == c_name for c in table.columns):
                            st.warning("Column name already exists in this table.")
                         else:
                            table.columns.append(ColumnConfig(name=c_name, type=c_type))
                            st.rerun()
                    else:
                        st.warning("Column name required.")

            # List Columns
            if table.columns:
                display_columns_config(table, table_idx)

def display_columns_config(table: TableConfig, table_idx: int):
     for col_idx, col in enumerate(table.columns):
        with st.expander(f"Column: {col.name} ({col.type})"):
            c1, c2 = st.columns(2)
            with c1:
                col.null_percentage = st.slider("Null %", 0, 100, col.null_percentage, key=f"null_{table_idx}_{col_idx}")
            with c2:
                if st.button("Remove Column", key=f"rm_col_{table_idx}_{col_idx}"):
                    table.columns.pop(col_idx)
                    st.rerun()
            
            # Type specific configs
            if col.type == 'select':
                options_str = st.text_input("Options (comma separated)", value=",".join(col.options) if col.options else "A,B,C", key=f"opt_{table_idx}_{col_idx}")
                col.options = [opt.strip() for opt in options_str.split(",") if opt.strip()]
                
                col.distribution = st.text_input("Distribution (e.g. 1:2:1)", value=col.distribution if col.distribution else "", key=f"dist_{table_idx}_{col_idx}")
            
            elif col.type == 'integer':
                c3, c4 = st.columns(2)
                col.min_value = c3.number_input("Min", value=col.min_value if col.min_value is not None else 0, key=f"min_{table_idx}_{col_idx}")
                col.max_value = c4.number_input("Max", value=col.max_value if col.max_value is not None else 100, key=f"max_{table_idx}_{col_idx}")
            
            elif col.type == 'id':
                col.min_value = st.number_input("Start Value", value=col.min_value if col.min_value is not None else 1, min_value=0, key=f"start_{table_idx}_{col_idx}")
            
            elif col.type == 'dimension':
                dim_tables = list(st.session_state.dimension_tables.keys())
                if not dim_tables:
                    st.warning("No dimension tables uploaded. Please go to 'Dimension Tables' tab.")
                else:
                    c3, c4 = st.columns(2)
                    
                    # Select Dimension Table
                    current_dim_table = col.dimension_table if col.dimension_table in dim_tables else dim_tables[0]
                    col.dimension_table = c3.selectbox("Dimension Table", dim_tables, index=dim_tables.index(current_dim_table), key=f"dim_tbl_{table_idx}_{col_idx}")
                    
                    # Select Column from Dimension Table
                    if col.dimension_table:
                        df = st.session_state.dimension_tables[col.dimension_table]
                        cols = list(df.columns)
                        current_dim_col = col.dimension_column if col.dimension_column in cols else cols[0]
                        col.dimension_column = c4.selectbox("Column", cols, index=cols.index(current_dim_col), key=f"dim_col_{table_idx}_{col_idx}")


def render_relationships_tab():
    st.header("Configure Relationships")
    
    if len(st.session_state.schema_config.tables) < 2:
        st.info("Need at least 2 tables to define relationships.")
        return

    # Add Relationship
    with st.expander("Add Relationship", expanded=True):
        tables = [t.name for t in st.session_state.schema_config.tables]
        
        c1, c2 = st.columns(2)
        source_table_name = c1.selectbox("Source Table", tables, key="rel_src_tbl")
        target_table_name = c2.selectbox("Target Table", tables, key="rel_tgt_tbl")

        # Get columns for selected tables
        source_table = next(t for t in st.session_state.schema_config.tables if t.name == source_table_name)
        target_table = next(t for t in st.session_state.schema_config.tables if t.name == target_table_name)
        
        source_cols = [c.name for c in source_table.columns]
        target_cols = [c.name for c in target_table.columns]
        
        c3, c4 = st.columns(2)
        source_col = c3.selectbox("Source Column (FK)", source_cols, key="rel_src_col", disabled=not source_cols)
        target_col = c4.selectbox("Target Column (PK)", target_cols, key="rel_tgt_col", disabled=not target_cols)

        if st.button("Add Relationship"):
            if source_table_name == target_table_name:
                st.error("Source and Target tables must be different.")
            elif not source_col or not target_col:
                st.error("Please select columns.")
            else:
                # Check for existing
                exists = any(r.source_table == source_table_name and r.source_column == source_col for r in st.session_state.schema_config.relationships)
                if exists:
                    st.error("Relationship for this source column already exists.")
                else:
                    rel = RelationshipConfig(
                        source_table=source_table_name, source_column=source_col,
                        target_table=target_table_name, target_column=target_col
                    )
                    st.session_state.schema_config.relationships.append(rel)
                    st.success("Relationship added.")
                    st.rerun()

    # List Relationships
    if st.session_state.schema_config.relationships:
        st.subheader("Existing Relationships")
        for idx, rel in enumerate(st.session_state.schema_config.relationships):
            col1, col2 = st.columns([5, 1])
            with col1:
                st.write(f"**{rel.source_table}.{rel.source_column}** -> **{rel.target_table}.{rel.target_column}**")
            with col2:
                if st.button("Delete", key=f"del_rel_{idx}"):
                    st.session_state.schema_config.relationships.pop(idx)
                    st.rerun()

def render_dimension_tab():
    st.header("Manage Dimension Tables")
    st.markdown("Upload CSV files to use as dimension tables for sampling data.")

    uploaded_files = st.file_uploader("Upload CSVs", type="csv", accept_multiple_files=True)
    
    if uploaded_files:
        for uploaded_file in uploaded_files:
            # Check if already exists to avoid re-reading every rerun if we were persisting, 
            # but with streamlit uploader it re-uploads.
            # We'll just read it and update session state.
            try:
                # Sanitize name
                table_name = uploaded_file.name.replace(".csv", "")
                df = pd.read_csv(uploaded_file)
                st.session_state.dimension_tables[table_name] = df
                st.success(f"Loaded {table_name}: {df.shape[0]} rows, {df.shape[1]} columns")
            except Exception as e:
                st.error(f"Error reading {uploaded_file.name}: {e}")

    # Display existing dimension tables
    if st.session_state.dimension_tables:
        st.subheader("Loaded Tables")
        for name, df in st.session_state.dimension_tables.items():
            with st.expander(f"{name} ({df.shape[0]} rows)"):
                st.dataframe(df.head())
                if st.button(f"Remove {name}", key=f"rm_dim_{name}"):
                    del st.session_state.dimension_tables[name]
                    st.rerun()
    else:
        st.info("No dimension tables loaded.")

def render_generate_tab(locale, seed):
    st.header("Generate Data")
    
    if st.button("Generate Data", type="primary"):
        try:
            generator = DataGenerator(st.session_state.schema_config, locale, seed, st.session_state.dimension_tables)
            st.session_state.generated_data = generator.generate()
            st.success("Data Generated Successfully!")
        except Exception as e:
            st.error(f"Error generating data: {str(e)}")
            st.exception(e)
            
    if 'generated_data' in st.session_state and st.session_state.generated_data:
        # Create ZIP buffer
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "w") as zf:
            for table_name, df in st.session_state.generated_data.items():
                csv_data = df.to_csv(index=False).encode('utf-8')
                zf.writestr(f"{table_name}.csv", csv_data)
        
        # Download Button for ZIP
        st.download_button(
            label="Download All Tables (ZIP)",
            data=zip_buffer.getvalue(),
            file_name="generated_data.zip",
            mime="application/zip",
            type="primary"
        )
        
        # Display Data
        for table_name, df in st.session_state.generated_data.items():
            st.subheader(f"Table: {table_name}")
            st.dataframe(df.head())

if __name__ == "__main__":
    main()
