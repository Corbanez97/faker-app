import pandas as pd
import os

# Configuration
INPUT_FILE = 'data/Melhoria Individual - Carga Inicial das Tabelas.xlsx'
OUTPUT_DIR = 'data'

def extract_dimensions():
    print(f"Reading from {INPUT_FILE}...")
    xl = pd.ExcelFile(INPUT_FILE)
    
    # 1. Extract and Filter _tbFabricas
    print("Processing _tbFabricas...")
    df_fabricas = pd.read_excel(xl, sheet_name='_tbFabricas', header=1)
    
    # Remove Unnamed columns if any (usually index 0)
    df_fabricas = df_fabricas.loc[:, ~df_fabricas.columns.str.contains('^Unnamed')]
    
    # Filter IDs 126, 127, 128
    filtered_fabricas = df_fabricas[df_fabricas['ID'].isin([126, 127, 128])]
    
    output_path_fabricas = os.path.join(OUTPUT_DIR, '_tbFabricas.csv')
    filtered_fabricas.to_csv(output_path_fabricas, index=False)
    print(f"Saved {output_path_fabricas} with {len(filtered_fabricas)} rows.")
    
    # Get unique Fabrica/Area combinations to filter Aprovadores
    # Using Fabrica and Area to be specific, or just Fabrica if that's the intended link.
    # Based on data preview, Fabrica seems to be the main grouping key.
    valid_fabricas = filtered_fabricas['Fabrica'].unique()
    valid_areas = filtered_fabricas['Area'].unique() # Might be needed if Aprovadores are per area
    
    # 2. Extract and Filter _tbAprovadores
    print("Processing _tbAprovadores...")
    df_aprovadores = pd.read_excel(xl, sheet_name='_tbAprovadores', header=1)
    df_aprovadores = df_aprovadores.loc[:, ~df_aprovadores.columns.str.contains('^Unnamed')]
    
    # Filter based on Fabrica matching the filtered fabricas
    filtered_aprovadores = df_aprovadores[df_aprovadores['Fabrica'].isin(valid_fabricas)]

    output_path_aprovadores = os.path.join(OUTPUT_DIR, '_tbAprovadores.csv')
    filtered_aprovadores.to_csv(output_path_aprovadores, index=False)
    print(f"Saved {output_path_aprovadores} with {len(filtered_aprovadores)} rows.")

    # 3. Extract other tables
    other_sheets = [s for s in xl.sheet_names if s not in ['_tbFabricas', '_tbAprovadores']]
    
    for sheet in other_sheets:
        print(f"Processing {sheet}...")
        try:
            # Check if header is at row 1 (index 1) for these as well
            # We'll try to sniff it. If row 0 is empty/NaN, use row 1.
            df_temp = pd.read_excel(xl, sheet_name=sheet, header=0)
            if df_temp.columns[0].startswith('Unnamed') and df_temp.iloc[0].isna().all():
                 # likely header is at 1
                 df = pd.read_excel(xl, sheet_name=sheet, header=1)
            else:
                 # Check if the first row looks like a header (e.g. ID column)
                 # Re-read with header 1 if column 0 is Unnamed
                 df_check = pd.read_excel(xl, sheet_name=sheet, header=1)
                 if 'ID' in df_check.columns or 'Código' in df_check.columns or 'Tipo' in df_check.columns:
                     df = df_check
                 else:
                     df = df_temp

            df = df.loc[:, ~df.columns.str.contains('^Unnamed')]
            
            # Sanitize filename
            safe_name = sheet.replace(' ', '_').replace('CLASSIFICAÇÃO_DA_MELHORIA', 'tb_Classificacao')
            if 'CLASSIFICAÇÃO' in sheet: # Handle unicode chars or specific mapping
                safe_name = 'tb_Classificacao'
                
            output_path = os.path.join(OUTPUT_DIR, f"{safe_name}.csv")
            df.to_csv(output_path, index=False)
            print(f"Saved {output_path} with {len(df)} rows.")
            
        except Exception as e:
            print(f"Error processing {sheet}: {e}")

if __name__ == "__main__":
    extract_dimensions()
