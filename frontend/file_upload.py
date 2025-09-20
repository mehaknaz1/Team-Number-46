# frontend/file_upload.py
"""
File Upload Interface for Inventory AI System

Handles file uploads (CSV, Excel, PDF) and data import functionality.
"""

import streamlit as st
import pandas as pd
from typing import Dict, List, Optional
import sys
import os
from io import BytesIO
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.data_parser import DataParser, detect_file_type, create_sample_template
from database.db_handler import (
    batch_update_inventory, 
    batch_insert_sales, 
    clear_inventory_data,
    clear_sales_data,
    get_inventory_stats
)


def render_file_upload_section():
    """Render the main file upload interface"""
    st.subheader("📁 Import Data from Files")
    
    # File upload section
    uploaded_file = st.file_uploader(
        "Choose a file to import",
        type=['csv', 'xlsx', 'xls', 'pdf'],
        help="Upload CSV, Excel, or PDF files containing inventory data"
    )
    
    if uploaded_file is not None:
        process_uploaded_file(uploaded_file)
    
    # Show sample template
    render_sample_template()


def process_uploaded_file(uploaded_file):
    """Process the uploaded file"""
    st.markdown("---")
    
    # Detect file type
    file_type = detect_file_type(uploaded_file.name)
    
    if file_type == 'unknown':
        st.error("❌ Unsupported file type. Please upload CSV, Excel, or PDF files.")
        return
    
    # Show file info
    col1, col2, col3 = st.columns(3)
    with col1:
        st.info(f"📄 **File:** {uploaded_file.name}")
    with col2:
        st.info(f"🔧 **Type:** {file_type.upper()}")
    with col3:
        st.info(f"📊 **Size:** {uploaded_file.size:,} bytes")
    
    # Parse the file
    with st.spinner("📄 Parsing file..."):
        parser = DataParser()
        result = parser.parse_file(uploaded_file, file_type)
    
    if not result['success']:
        st.error(f"❌ **Parsing Error:** {result['error']}")
        return
    
    df = result['data']
    metadata = result['metadata']
    
    # Show parsing results
    st.success(f"✅ File parsed successfully!")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Rows", metadata.get('rows', 0))
    with col2:
        st.metric("Columns", len(metadata.get('columns', [])))
    with col3:
        st.metric("File Type", metadata.get('file_type', 'Unknown').upper())
    
    # Show data preview
    render_data_preview(df)
    
    # Column mapping
    render_column_mapping(df, parser)
    
    # Data validation and import
    render_data_import(df, parser)


def render_data_preview(df: pd.DataFrame):
    """Render data preview section"""
    st.subheader("👀 Data Preview")
    
    # Show first few rows
    st.dataframe(df.head(10), use_container_width=True)
    
    # Show data info
    col1, col2 = st.columns(2)
    
    with col1:
        st.write("**Column Information:**")
        for col in df.columns:
            null_count = df[col].isnull().sum()
            dtype = str(df[col].dtype)
            st.write(f"- {col}: {dtype} ({null_count} nulls)")
    
    with col2:
        st.write("**Data Statistics:**")
        st.write(f"- Total rows: {len(df)}")
        st.write(f"- Total columns: {len(df.columns)}")
        st.write(f"- Memory usage: {df.memory_usage(deep=True).sum() / 1024:.1f} KB")


def render_column_mapping(df: pd.DataFrame, parser: DataParser):
    """Render column mapping interface"""
    st.subheader("🗺️ Column Mapping")
    
    # Get suggested mapping
    suggested_mapping = parser.map_columns_to_inventory(df)
    
    st.info("""
    **Map your file columns to inventory fields:**
    - **Product ID**: Unique identifier for each product
    - **Product Name**: Name/description of the product  
    - **Current Stock**: Number of units in stock
    """)
    
    # Create mapping interface
    mapping = {}
    columns = df.columns.tolist()
    
    col1, col2 = st.columns(2)
    
    with col1:
        mapping['product_id'] = st.selectbox(
            "Product ID Column",
            [''] + columns,
            index=columns.index(suggested_mapping.get('product_id', '')) + 1 if suggested_mapping.get('product_id') in columns else 0,
            help="Select the column containing product IDs/SKUs"
        )
        
        mapping['product_name'] = st.selectbox(
            "Product Name Column", 
            [''] + columns,
            index=columns.index(suggested_mapping.get('product_name', '')) + 1 if suggested_mapping.get('product_name') in columns else 0,
            help="Select the column containing product names"
        )
    
    with col2:
        mapping['current_stock'] = st.selectbox(
            "Current Stock Column",
            [''] + columns,
            index=columns.index(suggested_mapping.get('current_stock', '')) + 1 if suggested_mapping.get('current_stock') in columns else 0,
            help="Select the column containing stock quantities"
        )
        
        # Optional fields
        mapping['category'] = st.selectbox(
            "Category Column (Optional)",
            [''] + columns,
            index=columns.index(suggested_mapping.get('category', '')) + 1 if suggested_mapping.get('category') in columns else 0,
            help="Select the column containing product categories"
        )
    
    # Store mapping in session state
    st.session_state['column_mapping'] = mapping
    
    return mapping


def render_data_import(df: pd.DataFrame, parser: DataParser):
    """Render data import section"""
    st.subheader("📥 Import Data")
    
    mapping = st.session_state.get('column_mapping', {})
    
    # Validate mapping
    required_fields = ['product_id', 'product_name', 'current_stock']
    missing_fields = [field for field in required_fields if not mapping.get(field)]
    
    if missing_fields:
        st.error(f"❌ Please map the following required fields: {', '.join(missing_fields)}")
        return
    
    # Validate data
    with st.spinner("✅ Validating data..."):
        validation = parser.validate_inventory_data(df, mapping)
    
    # Show validation results
    if validation['valid']:
        st.success("✅ Data validation passed!")
    else:
        st.error("❌ Data validation failed!")
        for error in validation['errors']:
            st.error(f"- {error}")
        return
    
    # Show warnings
    if validation['warnings']:
        st.warning("⚠️ Data validation warnings:")
        for warning in validation['warnings']:
            st.warning(f"- {warning}")
    
    # Show statistics
    if validation['stats']:
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Unique Products", validation['stats'].get('unique_products', 0))
        with col2:
            st.metric("Total Items", validation['stats'].get('total_items', 0))
        with col3:
            st.metric("Avg Stock", f"{validation['stats'].get('avg_stock', 0):.1f}")
    
    # Import options
    st.markdown("### Import Options")
    
    col1, col2 = st.columns(2)
    
    with col1:
        import_mode = st.radio(
            "Import Mode",
            ["Update Existing (Add/Update)", "Replace All Data"],
            help="Choose how to handle existing data"
        )
    
    with col2:
        data_type = st.radio(
            "Data Type",
            ["Inventory Data", "Sales Data"],
            help="Choose the type of data you're importing"
        )
    
    # Preview mapped data
    if st.button("👀 Preview Mapped Data"):
        preview_mapped_data(df, mapping)
    
    # Import button
    if st.button("📥 Import Data", type="primary"):
        import_data_to_database(df, mapping, import_mode, data_type)


def preview_mapped_data(df: pd.DataFrame, mapping: Dict):
    """Preview the data after column mapping"""
    st.subheader("🔍 Mapped Data Preview")
    
    # Create preview dataframe
    preview_data = {}
    
    for field, column in mapping.items():
        if column and column in df.columns:
            preview_data[field.replace('_', ' ').title()] = df[column].head(10)
    
    if preview_data:
        preview_df = pd.DataFrame(preview_data)
        st.dataframe(preview_df, use_container_width=True)
    else:
        st.warning("No data mapped. Please select columns first.")


def import_data_to_database(df: pd.DataFrame, mapping: Dict, import_mode: str, data_type: str):
    """Import data to database"""
    
    try:
        if data_type == "Inventory Data":
            # Prepare inventory data
            inventory_data = []
            
            for _, row in df.iterrows():
                item = {}
                for field, column in mapping.items():
                    if column and column in df.columns:
                        value = row[column]
                        
                        # Convert stock to integer
                        if field == 'current_stock':
                            try:
                                value = int(float(value)) if pd.notna(value) else 0
                            except (ValueError, TypeError):
                                value = 0
                        
                        # Clean string values
                        elif isinstance(value, str):
                            value = value.strip()
                        
                        item[field] = value
                
                # Only add if we have required fields
                if item.get('product_id') and item.get('product_name'):
                    inventory_data.append(item)
            
            # Clear data if replacing
            if import_mode == "Replace All Data":
                clear_inventory_data()
                st.info("🗑️ Cleared existing inventory data")
            
            # Import data with progress bar
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            status_text.text("📥 Preparing to import data...")
            progress_bar.progress(10)
            
            status_text.text("📥 Importing inventory data...")
            progress_bar.progress(50)
            
            result = batch_update_inventory(inventory_data)
            
            progress_bar.progress(90)
            status_text.text("✅ Import completed!")
            progress_bar.progress(100)
            
            st.success(f"✅ Import completed!")
            st.info(f"📊 **Results:** {result['inserted']} new items, {result['updated']} updated items")
            
            # Clear progress indicators
            progress_bar.empty()
            status_text.empty()
            
        elif data_type == "Sales Data":
            # For sales data, we'd need date and units_sold columns
            st.warning("Sales data import requires date and units_sold columns. Please ensure your file has these fields.")
            
            # This would be implemented similarly to inventory data
            st.info("Sales data import feature coming soon!")
        
        # Force data refresh by updating session state
        st.session_state.data_refresh_key += 1
        # Refresh the page to show updated data
        st.rerun()
        
    except Exception as e:
        st.error(f"❌ Import failed: {str(e)}")


def render_unified_download_button():
    """Render a single download button with format selection"""
    
    # Format selection
    format_choice = st.selectbox(
        "Choose template format:",
        ["CSV", "Excel", "PDF"],
        help="Select the format for your sample template"
    )
    
    # Download button
    if st.button(f"📥 Download {format_choice} Template", type="primary"):
        sample_df = create_sample_template()
        
        if format_choice == "CSV":
            # Generate CSV
            csv_data = sample_df.to_csv(index=False)
            st.download_button(
                label="📄 Download CSV Template",
                data=csv_data,
                file_name="inventory_template.csv",
                mime="text/csv",
                help="Download CSV template file"
            )
            
        elif format_choice == "Excel":
            # Generate Excel
            output = BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                sample_df.to_excel(writer, sheet_name='Inventory Template', index=False)
                
                # Add formatting instructions to a second sheet
                instructions_df = pd.DataFrame({
                    'Field': ['Product ID', 'Product Name', 'Current Stock', 'Category', 'Price'],
                    'Description': [
                        'Unique identifier for each product (e.g., ITEM001)',
                        'Name or description of the product',
                        'Number of units currently in stock',
                        'Product category (optional)',
                        'Product price (optional)'
                    ],
                    'Example': ['ITEM001', 'Gaming Laptop', '50', 'Electronics', '1299.99'],
                    'Required': ['Yes', 'Yes', 'Yes', 'No', 'No']
                })
                instructions_df.to_excel(writer, sheet_name='Instructions', index=False)
            
            excel_data = output.getvalue()
            st.download_button(
                label="📊 Download Excel Template",
                data=excel_data,
                file_name="inventory_template.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                help="Download Excel template with instructions"
            )
            
        elif format_choice == "PDF":
            # Generate PDF
            pdf_data = generate_pdf_template(sample_df)
            st.download_button(
                label="📄 Download PDF Template",
                data=pdf_data,
                file_name="inventory_template.pdf",
                mime="application/pdf",
                help="Download PDF template with sample data"
            )


def generate_pdf_template(df: pd.DataFrame) -> bytes:
    """Generate PDF template with sample data"""
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import letter
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.units import inch
        import io
        
        # Create PDF in memory
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        
        # Get styles
        styles = getSampleStyleSheet()
        title_style = styles['Title']
        normal_style = styles['Normal']
        
        # Title
        title = Paragraph("Inventory Template", title_style)
        
        # Instructions
        instructions = Paragraph("""
        <b>Instructions:</b><br/>
        1. Use the table below as a reference for your data format<br/>
        2. Required fields: Product ID, Product Name, Current Stock<br/>
        3. Optional fields: Category, Price<br/>
        4. Save your data as CSV, Excel, or PDF format<br/>
        5. Upload using the file upload interface above
        """, normal_style)
        
        # Create table from DataFrame
        table_data = [df.columns.tolist()] + df.values.tolist()
        
        # Create table
        table = Table(table_data)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        # Build PDF
        elements = [title, Spacer(1, 12), instructions, Spacer(1, 12), table]
        doc.build(elements)
        
        # Get PDF data
        pdf_data = buffer.getvalue()
        buffer.close()
        
        return pdf_data
        
    except ImportError:
        # Fallback: create a simple text-based PDF
        return generate_simple_pdf_template(df)


def generate_simple_pdf_template(df: pd.DataFrame) -> bytes:
    """Generate a simple PDF template without reportlab"""
    try:
        import PyPDF2
        from io import BytesIO
        
        # Create a simple text-based template
        template_text = f"""
INVENTORY TEMPLATE
==================

Instructions:
1. Use the table below as a reference for your data format
2. Required fields: Product ID, Product Name, Current Stock
3. Optional fields: Category, Price
4. Save your data as CSV, Excel, or PDF format
5. Upload using the file upload interface

Sample Data:
{df.to_string(index=False)}

Format Requirements:
- Product ID: Unique identifier (text, e.g., 'ITEM001')
- Product Name: Product name or description (text)
- Current Stock: Number of units in stock (number, e.g., 50)
- Category: Product category (optional, text)
- Price: Product price (optional, number)
        """
        
        # For now, return the text as bytes (in a real implementation, you'd use a PDF library)
        return template_text.encode('utf-8')
        
    except Exception as e:
        # Ultimate fallback - return CSV data
        csv_data = df.to_csv(index=False)
        return csv_data.encode('utf-8')


def render_sample_template():
    """Render sample template section"""
    st.markdown("---")
    st.subheader("📋 Sample Template")
    
    st.info("""
    **Need help formatting your data?** Download our sample template to see the expected format.
    """)
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Single download button with format selection
        render_unified_download_button()
    
    with col2:
        if st.button("📊 Show Template Format"):
            sample_df = create_sample_template()
            st.dataframe(sample_df, use_container_width=True)
    
    # Show format requirements
    st.markdown("### 📝 Format Requirements")
    
    requirements = {
        "Product ID": "Unique identifier (text, e.g., 'ITEM001')",
        "Product Name": "Product name or description (text)",
        "Current Stock": "Number of units in stock (number, e.g., 50)",
        "Category": "Product category (optional, text)",
        "Price": "Product price (optional, number)"
    }
    
    for field, description in requirements.items():
        st.write(f"**{field}:** {description}")


def render_data_management():
    """Render data management section"""
    st.subheader("🗃️ Data Management")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("📊 View Statistics", help="View current inventory statistics"):
            show_inventory_stats()
    
    with col2:
        if st.button("🗑️ Clear Inventory", help="Clear all inventory data"):
            if st.session_state.get('confirm_clear_inventory', False):
                with st.spinner("🗑️ Clearing inventory data..."):
                    clear_inventory_data()
                    st.success("✅ Inventory data cleared!")
                    st.session_state.confirm_clear_inventory = False
                    # Force data refresh by updating session state
                    st.session_state.data_refresh_key += 1
                    st.rerun()
            else:
                st.session_state.confirm_clear_inventory = True
                st.warning("⚠️ Click again to confirm clearing all inventory data")
    
    with col3:
        if st.button("🗑️ Clear Sales", help="Clear all sales data"):
            if st.session_state.get('confirm_clear_sales', False):
                with st.spinner("🗑️ Clearing sales data..."):
                    clear_sales_data()
                    st.success("✅ Sales data cleared!")
                    st.session_state.confirm_clear_sales = False
                    # Force data refresh by updating session state
                    st.session_state.data_refresh_key += 1
                    st.rerun()
            else:
                st.session_state.confirm_clear_sales = True
                st.warning("⚠️ Click again to confirm clearing all sales data")


def show_inventory_stats():
    """Show inventory statistics"""
    try:
        with st.spinner("📊 Loading inventory statistics..."):
            stats = get_inventory_stats()
        
        st.subheader("📊 Inventory Statistics")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Products", stats['total_products'])
        
        with col2:
            st.metric("Total Stock", f"{stats['total_stock']:,}")
        
        with col3:
            st.metric("Low Stock Items", stats['low_stock_items'])
        
        with col4:
            st.metric("Unique Products", stats['unique_products'])
        
    except Exception as e:
        st.error(f"Error loading statistics: {e}")


def main():
    """Main file upload interface"""
    st.title("📁 Data Import & Management")
    
    tab1, tab2 = st.tabs(["📁 Import Data", "🗃️ Manage Data"])
    
    with tab1:
        render_file_upload_section()
    
    with tab2:
        render_data_management()


if __name__ == "__main__":
    main()
