"""
Centralized file handling utilities for the Construction Project Planner
"""
import pandas as pd
import logging
from typing import Union, Optional, Dict, Any, Tuple
import io
import streamlit as st
import numpy as np
from openpyxl.utils import get_column_letter
import json

logger = logging.getLogger(__name__)

class FileHandler:
    """Professional file handling with validation and error recovery"""
    
    # Supported file formats and their readers
    SUPPORTED_EXTENSIONS = {
        '.csv': 'csv',
        '.xlsx': 'excel', 
        '.xls': 'excel',
        '.json': 'json'
    }
    
    # Expected column mappings for different template types
    TEMPLATE_COLUMNS = {
        'tasks': ['id', 'name', 'discipline', 'sub_discipline', 'base_duration', 
                 'duration_method', 'unit_duration', 'resource_type', 'task_type',
                 'min_crews_needed', 'min_equipment_needed', 'predecessors',
                 'cross_floor_links', 'repeat_on_floor', 'delay', 'weather_sensitive',
                 'quality_gate', 'included'],
        
        'workers': ['WorkerType', 'Count', 'HourlyRate', 'ProductivityRates', 
                   'Skills', 'MaxCrews'],
        
        'equipment': ['EquipmentType', 'Count', 'HourlyRate', 'ProductivityRates',
                     'Type', 'MaxEquipment'],
        
        'quantity': ['TaskID', 'TaskName', 'Discipline', 'Zone', 'Floor', 'Quantity']
    }
    
    @staticmethod
    def read_uploaded_file(file, file_type: str = None) -> Tuple[Optional[pd.DataFrame], Optional[str]]:
        """
        Read uploaded file with comprehensive error handling
        
        Args:
            file: Uploaded file object or DataFrame
            file_type: Optional hint about file type ('tasks', 'workers', etc.)
            
        Returns:
            Tuple[DataFrame, error_message] - Returns (None, error) on failure
        """
        try:
            # Handle None case
            if file is None:
                return None, "No file provided"
            
            # If already a DataFrame
            if isinstance(file, pd.DataFrame):
                return file, None
            
            # Get file info
            file_info = FileHandler.get_file_info(file)
            
            # Validate file extension
            if not FileHandler.validate_file_extension(file_info['name']):
                return None, f"Unsupported file type. Supported: {list(FileHandler.SUPPORTED_EXTENSIONS.keys())}"
            
            # Reset file pointer
            if hasattr(file, 'seek'):
                file.seek(0)
            
            # Read based on extension
            ext = file_info['name'].lower().split('.')[-1]
            
            if ext == 'csv':
                df = pd.read_csv(file)
            elif ext in ['xlsx', 'xls']:
                # Try to read first sheet
                df = pd.read_excel(file, engine='openpyxl')
            elif ext == 'json':
                content = file.read().decode() if hasattr(file, 'read') else file
                data = json.loads(content)
                df = pd.DataFrame(data)
            else:
                return None, f"Unsupported file format: {ext}"
            
            # Basic validation
            if df.empty:
                return None, "File is empty"
            
            # Validate columns if file_type provided
            if file_type and file_type in FileHandler.TEMPLATE_COLUMNS:
                missing_cols = FileHandler.validate_template_columns(df, file_type)
                if missing_cols:
                    logger.warning(f"Missing columns in {file_type} template: {missing_cols}")
                    # We'll still return the DataFrame but with warning
            
            logger.info(f"Successfully read {len(df)} rows from {file_info['name']}")
            return df, None
            
        except pd.errors.EmptyDataError:
            return None, "File appears to be empty"
        except pd.errors.ParserError as e:
            return None, f"Error parsing file: {str(e)}"
        except Exception as e:
            logger.error(f"Error reading file: {e}", exc_info=True)
            return None, f"Failed to read file: {str(e)}"
    
    @staticmethod
    def sanitize_dataframe(df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean and sanitize DataFrame
        
        Args:
            df: Input DataFrame
            
        Returns:
            Cleaned DataFrame
        """
        if df.empty:
            return df
        
        df_clean = df.copy()
        
        # Remove completely empty rows
        df_clean = df_clean.dropna(how='all')
        
        # Trim whitespace from string columns
        for col in df_clean.select_dtypes(include=['object']).columns:
            df_clean[col] = df_clean[col].astype(str).str.strip()
        
        # Replace empty strings with NaN
        df_clean = df_clean.replace(r'^\s*$', np.nan, regex=True)
        
        # Convert numeric columns - FIX: Remove errors='ignore' parameter
        for col in df_clean.columns:
            if df_clean[col].dtype == 'object':
                # Try to convert to numeric
                try:
                    df_clean[col] = pd.to_numeric(df_clean[col])
                except (ValueError, TypeError):
                    # If conversion fails, leave as is
                    pass
        
        return df_clean

    @staticmethod
    def read_multiple_sheets(file) -> Dict[str, pd.DataFrame]:
        """
        Read all sheets from an Excel file
        
        Args:
            file: Excel file object
            
        Returns:
            Dictionary of {sheet_name: DataFrame}
        """
        try:
            if hasattr(file, 'seek'):
                file.seek(0)
            
            xls = pd.ExcelFile(file, engine='openpyxl')
            sheets = {}
            
            for sheet_name in xls.sheet_names:
                try:
                    df = pd.read_excel(xls, sheet_name=sheet_name)
                    if not df.empty:
                        sheets[sheet_name] = df
                except Exception as e:
                    logger.warning(f"Error reading sheet {sheet_name}: {e}")
            
            return sheets
            
        except Exception as e:
            logger.error(f"Error reading multiple sheets: {e}")
            return {}
    
    @staticmethod
    def validate_file_extension(filename: str) -> bool:
        """Validate file extension against supported types"""
        if not filename:
            return False
        
        filename = filename.lower()
        return any(filename.endswith(ext) for ext in FileHandler.SUPPORTED_EXTENSIONS)
    
    @staticmethod
    def validate_template_columns(df: pd.DataFrame, template_type: str) -> list:
        """
        Validate that DataFrame has required columns for template type
        
        Args:
            df: DataFrame to validate
            template_type: Type of template ('tasks', 'workers', etc.)
            
        Returns:
            List of missing required columns
        """
        if template_type not in FileHandler.TEMPLATE_COLUMNS:
            return []
        
        required_cols = FileHandler.TEMPLATE_COLUMNS[template_type]
        missing_cols = [col for col in required_cols if col not in df.columns]
        
        return missing_cols
    
    @staticmethod
    def get_file_info(file) -> dict:
        """Get comprehensive file metadata"""
        info = {
            'name': 'unknown',
            'type': 'unknown',
            'size': 0,
            'size_mb': 0,
            'rows': 0,
            'columns': 0
        }
        
        try:
            # Get name
            if hasattr(file, 'name'):
                info['name'] = file.name
                # Extract extension
                if '.' in file.name:
                    info['type'] = file.name.split('.')[-1].lower()
            
            # Get size
            if hasattr(file, 'size'):
                info['size'] = file.size
            elif hasattr(file, 'tell'):
                current_pos = file.tell()
                file.seek(0, 2)  # Seek to end
                info['size'] = file.tell()
                file.seek(current_pos)  # Reset
            
            # Convert to MB
            info['size_mb'] = info['size'] / (1024 * 1024)
            
            # Try to get row/column count if it's a DataFrame
            if isinstance(file, pd.DataFrame):
                info['rows'] = len(file)
                info['columns'] = len(file.columns)
            
            return info
            
        except Exception:
            return info
    
    @staticmethod
    def create_excel_with_validation(dataframes: Dict[str, pd.DataFrame]) -> bytes:
        """
        Create an Excel file with multiple sheets and validation
        
        Args:
            dataframes: Dictionary of {sheet_name: DataFrame}
            
        Returns:
            Excel file as bytes
        """
        output = io.BytesIO()
        
        try:
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                for sheet_name, df in dataframes.items():
                    # Clean sheet name (Excel has restrictions)
                    clean_name = sheet_name[:31]  # Excel sheet name max 31 chars
                    clean_name = ''.join(c for c in clean_name if c.isalnum() or c in ' _-')
                    
                    df.to_excel(writer, sheet_name=clean_name, index=False)
                    
                    # Auto-adjust column widths
                    worksheet = writer.sheets[clean_name]
                    for column in df.columns:
                        column_length = max(
                            df[column].astype(str).map(len).max(),
                            len(str(column))
                        )
                        col_idx = df.columns.get_loc(column) + 1
                        column_letter = get_column_letter(col_idx)
                        worksheet.column_dimensions[column_letter].width = min(column_length + 2, 50)
            
            output.seek(0)
            return output.getvalue()
            
        except Exception as e:
            logger.error(f"Error creating Excel file: {e}")
            raise
    
    @staticmethod
    def sanitize_dataframe(df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean and sanitize DataFrame
        
        Args:
            df: Input DataFrame
            
        Returns:
            Cleaned DataFrame
        """
        if df.empty:
            return df
        
        df_clean = df.copy()
        
        # Remove completely empty rows
        df_clean = df_clean.dropna(how='all')
        
        # Trim whitespace from string columns
        for col in df_clean.select_dtypes(include=['object']).columns:
            df_clean[col] = df_clean[col].astype(str).str.strip()
        
        # Replace empty strings with NaN
        df_clean = df_clean.replace(r'^\s*$', np.nan, regex=True)
        
        # Convert numeric columns
        for col in df_clean.columns:
            if df_clean[col].dtype == 'object':
                # Try to convert to numeric
                try:
                    df_clean[col] = pd.to_numeric(df_clean[col], errors='ignore')
                except:
                    pass
        
        return df_clean
    
    @staticmethod
    def detect_template_type(df: pd.DataFrame) -> Optional[str]:
        """
        Detect template type based on column patterns
        
        Args:
            df: DataFrame to analyze
            
        Returns:
            Detected template type or None
        """
        if df.empty:
            return None
        
        columns = set(df.columns.str.lower())
        
        # Check for tasks template
        task_indicators = {'id', 'name', 'discipline', 'duration'}
        if task_indicators.issubset(columns):
            return 'tasks'
        
        # Check for workers template
        worker_indicators = {'workertype', 'count', 'hourlyrate'}
        if worker_indicators.issubset(columns):
            return 'workers'
        
        # Check for equipment template
        equipment_indicators = {'equipmenttype', 'count', 'hourlyrate'}
        if equipment_indicators.issubset(columns):
            return 'equipment'
        
        # Check for quantity template
        quantity_indicators = {'taskid', 'zone', 'floor', 'quantity'}
        if quantity_indicators.issubset(columns):
            return 'quantity'
        
        return None

# Singleton instance for easy import
file_handler = FileHandler()