# utils/data_parser.py
"""
Data Parser for Inventory AI System

Handles parsing of CSV, Excel, and PDF files for inventory data import.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
import re
import logging
from io import BytesIO

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataParser:
    """Parser for different file formats"""
    
    def __init__(self):
        self.supported_formats = ['.csv', '.xlsx', '.xls', '.pdf']
    
    def parse_file(self, uploaded_file, file_type: str) -> Dict:
        """
        Parse uploaded file and extract inventory data
        
        Args:
            uploaded_file: Streamlit uploaded file object
            file_type: Type of file ('csv', 'excel', 'pdf')
            
        Returns:
            Dict with parsed data and metadata
        """
        try:
            if file_type.lower() == 'csv':
                return self._parse_csv(uploaded_file)
            elif file_type.lower() in ['excel', 'xlsx', 'xls']:
                return self._parse_excel(uploaded_file)
            elif file_type.lower() == 'pdf':
                return self._parse_pdf(uploaded_file)
            else:
                raise ValueError(f"Unsupported file type: {file_type}")
                
        except Exception as e:
            logger.error(f"Error parsing file: {e}")
            return {
                'success': False,
                'error': str(e),
                'data': None,
                'metadata': {}
            }
    
    def _parse_csv(self, uploaded_file) -> Dict:
        """Parse CSV file"""
        try:
            # Try different encodings
            encodings = ['utf-8', 'latin-1', 'cp1252']
            df = None
            
            for encoding in encodings:
                try:
                    uploaded_file.seek(0)  # Reset file pointer
                    df = pd.read_csv(uploaded_file, encoding=encoding)
                    break
                except UnicodeDecodeError:
                    continue
            
            if df is None:
                raise ValueError("Could not decode CSV file with any supported encoding")
            
            # Clean and validate data
            df_cleaned = self._clean_dataframe(df)
            
            return {
                'success': True,
                'data': df_cleaned,
                'metadata': {
                    'file_type': 'csv',
                    'rows': len(df_cleaned),
                    'columns': list(df_cleaned.columns),
                    'encoding': 'utf-8'
                }
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f"CSV parsing error: {str(e)}",
                'data': None,
                'metadata': {}
            }
    
    def _parse_excel(self, uploaded_file) -> Dict:
        """Parse Excel file"""
        try:
            uploaded_file.seek(0)
            
            # Read Excel file
            excel_file = pd.ExcelFile(uploaded_file)
            sheet_names = excel_file.sheet_names
            
            # Try to find the best sheet (look for common inventory sheet names)
            best_sheet = self._find_best_sheet(excel_file)
            df = pd.read_excel(excel_file, sheet_name=best_sheet)
            
            # Clean and validate data
            df_cleaned = self._clean_dataframe(df)
            
            return {
                'success': True,
                'data': df_cleaned,
                'metadata': {
                    'file_type': 'excel',
                    'sheet_name': best_sheet,
                    'available_sheets': sheet_names,
                    'rows': len(df_cleaned),
                    'columns': list(df_cleaned.columns)
                }
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f"Excel parsing error: {str(e)}",
                'data': None,
                'metadata': {}
            }
    
    def _parse_pdf(self, uploaded_file) -> Dict:
        """Parse PDF file (extract tables)"""
        try:
            import PyPDF2
            
            uploaded_file.seek(0)
            pdf_reader = PyPDF2.PdfReader(uploaded_file)
            
            # Extract text from all pages
            text_content = ""
            for page in pdf_reader.pages:
                text_content += page.extract_text() + "\n"
            
            # Try to extract tabular data from text
            df = self._extract_table_from_text(text_content)
            
            if df is None or df.empty:
                return {
                    'success': False,
                    'error': "No tabular data found in PDF. Please use CSV or Excel format.",
                    'data': None,
                    'metadata': {}
                }
            
            # Clean and validate data
            df_cleaned = self._clean_dataframe(df)
            
            return {
                'success': True,
                'data': df_cleaned,
                'metadata': {
                    'file_type': 'pdf',
                    'pages': len(pdf_reader.pages),
                    'rows': len(df_cleaned),
                    'columns': list(df_cleaned.columns),
                    'extraction_method': 'text_parsing'
                }
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f"PDF parsing error: {str(e)}",
                'data': None,
                'metadata': {}
            }
    
    def _clean_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean and standardize dataframe"""
        # Remove completely empty rows and columns
        df = df.dropna(how='all').dropna(axis=1, how='all')
        
        # Clean column names
        df.columns = df.columns.astype(str)
        df.columns = [col.strip().lower().replace(' ', '_').replace('-', '_') 
                     for col in df.columns]
        
        # Remove rows where all values are NaN
        df = df.dropna(how='all')
        
        # Reset index
        df = df.reset_index(drop=True)
        
        return df
    
    def _find_best_sheet(self, excel_file) -> str:
        """Find the best sheet to use from Excel file"""
        sheet_names = excel_file.sheet_names
        
        # Look for common inventory sheet names
        inventory_keywords = ['inventory', 'stock', 'products', 'items', 'data']
        
        for sheet in sheet_names:
            if any(keyword in sheet.lower() for keyword in inventory_keywords):
                return sheet
        
        # If no specific sheet found, use the first one
        return sheet_names[0]
    
    def _extract_table_from_text(self, text: str) -> Optional[pd.DataFrame]:
        """Extract tabular data from text content"""
        lines = text.split('\n')
        
        # Look for lines that might be table headers
        potential_headers = []
        data_rows = []
        
        for i, line in enumerate(lines):
            line = line.strip()
            if not line:
                continue
                
            # Check if line looks like headers (contains multiple words separated by spaces/tabs)
            parts = re.split(r'\s{2,}|\t', line)
            if len(parts) >= 2:
                if i < 10:  # First 10 lines are more likely to be headers
                    potential_headers.append((i, parts))
                else:
                    data_rows.append(parts)
        
        if not potential_headers or not data_rows:
            return None
        
        # Use the first potential header
        header_line_idx, header_parts = potential_headers[0]
        
        # Filter data rows that have similar structure
        filtered_rows = []
        for row in data_rows:
            if len(row) == len(header_parts):
                filtered_rows.append(row)
        
        if not filtered_rows:
            return None
        
        # Create DataFrame
        try:
            df = pd.DataFrame(filtered_rows, columns=header_parts)
            return df
        except Exception:
            return None
    
    def map_columns_to_inventory(self, df: pd.DataFrame) -> Dict:
        """
        Map dataframe columns to inventory fields
        
        Args:
            df: Parsed dataframe
            
        Returns:
            Dict with column mapping suggestions
        """
        columns = df.columns.tolist()
        mapping = {}
        
        # Common column name patterns
        patterns = {
            'product_id': ['id', 'product_id', 'sku', 'item_id', 'code', 'barcode'],
            'product_name': ['name', 'product_name', 'item_name', 'description', 'title'],
            'current_stock': ['stock', 'current_stock', 'quantity', 'qty', 'inventory', 'available'],
            'category': ['category', 'type', 'class', 'group', 'department'],
            'price': ['price', 'cost', 'unit_price', 'selling_price'],
            'supplier': ['supplier', 'vendor', 'manufacturer', 'brand']
        }
        
        for field, patterns_list in patterns.items():
            for col in columns:
                if any(pattern in col.lower() for pattern in patterns_list):
                    mapping[field] = col
                    break
        
        return mapping
    
    def validate_inventory_data(self, df: pd.DataFrame, mapping: Dict) -> Dict:
        """
        Validate inventory data before import
        
        Args:
            df: Dataframe with inventory data
            mapping: Column mapping dictionary
            
        Returns:
            Dict with validation results
        """
        validation_results = {
            'valid': True,
            'errors': [],
            'warnings': [],
            'stats': {}
        }
        
        required_fields = ['product_id', 'product_name', 'current_stock']
        
        # Check required fields
        for field in required_fields:
            if field not in mapping:
                validation_results['valid'] = False
                validation_results['errors'].append(f"Missing required field: {field}")
        
        if not validation_results['valid']:
            return validation_results
        
        # Validate data types and values
        try:
            # Check product_id
            if mapping['product_id'] in df.columns:
                product_ids = df[mapping['product_id']].dropna()
                if product_ids.empty:
                    validation_results['errors'].append("No valid product IDs found")
                else:
                    validation_results['stats']['unique_products'] = product_ids.nunique()
            
            # Check stock levels
            if mapping['current_stock'] in df.columns:
                stock_values = pd.to_numeric(df[mapping['current_stock']], errors='coerce')
                if stock_values.isna().all():
                    validation_results['errors'].append("No valid stock values found")
                else:
                    negative_stock = (stock_values < 0).sum()
                    if negative_stock > 0:
                        validation_results['warnings'].append(f"{negative_stock} items have negative stock")
                    
                    validation_results['stats']['total_items'] = len(stock_values.dropna())
                    validation_results['stats']['avg_stock'] = stock_values.mean()
            
            # Check product names
            if mapping['product_name'] in df.columns:
                product_names = df[mapping['product_name']].dropna()
                empty_names = product_names.isin(['', ' ']).sum()
                if empty_names > 0:
                    validation_results['warnings'].append(f"{empty_names} products have empty names")
            
        except Exception as e:
            validation_results['valid'] = False
            validation_results['errors'].append(f"Data validation error: {str(e)}")
        
        return validation_results


# Utility functions for the parser
def detect_file_type(filename: str) -> str:
    """Detect file type from filename"""
    filename_lower = filename.lower()
    
    if filename_lower.endswith('.csv'):
        return 'csv'
    elif filename_lower.endswith(('.xlsx', '.xls')):
        return 'excel'
    elif filename_lower.endswith('.pdf'):
        return 'pdf'
    else:
        return 'unknown'


def create_sample_template() -> pd.DataFrame:
    """Create a sample template for users"""
    sample_data = {
        'product_id': ['ITEM001', 'ITEM002', 'ITEM003'],
        'product_name': ['Sample Product 1', 'Sample Product 2', 'Sample Product 3'],
        'current_stock': [50, 25, 100],
        'category': ['Electronics', 'Clothing', 'Books'],
        'price': [29.99, 15.50, 9.99]
    }
    
    return pd.DataFrame(sample_data)


if __name__ == "__main__":
    # Test the parser
    parser = DataParser()
    print("Data parser initialized successfully")
    print(f"Supported formats: {parser.supported_formats}")
