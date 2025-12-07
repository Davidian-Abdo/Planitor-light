"""
Simple error handler for prototype
"""
import streamlit as st
import logging
import traceback

logger = logging.getLogger(__name__)

class ErrorHandler:
    """Simple error handler for prototype"""
    
    @staticmethod
    def handle_error(error: Exception, context: str = "", show_details: bool = False):
        """Handle error with logging and user feedback"""
        # Log the error
        logger.error(f"Error in {context}: {error}", exc_info=True)
        
        # Display to user
        st.error(f"❌ An error occurred in {context if context else 'the application'}")
        
        if show_details:
            with st.expander("Error Details"):
                st.code(str(error))
                st.code(traceback.format_exc())
    
    @staticmethod
    def wrap_with_error_handling(func):
        """Simple decorator for error handling"""
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                ErrorHandler.handle_error(e, func.__name__)
                return None
        return wrapper