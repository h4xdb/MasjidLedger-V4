"""Database utility functions for backup and restore operations"""

from app import db
import logging

def safe_db_operation(operation_func, *args, **kwargs):
    """
    Safely execute database operations with automatic retry on connection failures
    """
    max_retries = 3
    retry_count = 0
    
    while retry_count < max_retries:
        try:
            result = operation_func(*args, **kwargs)
            return result
        except Exception as e:
            retry_count += 1
            logging.warning(f"Database operation failed (attempt {retry_count}/{max_retries}): {str(e)}")
            
            # Clean up the session on error
            try:
                db.session.rollback()
            except:
                pass
            
            try:
                db.session.close()
            except:
                pass
            
            # If we've reached max retries, raise the exception
            if retry_count >= max_retries:
                raise e
            
            # Wait a bit before retrying
            import time
            time.sleep(1)
    
    return None

def batch_insert(model_class, data_list, batch_size=100, preserve_ids=False):
    """
    Insert data in batches to avoid overwhelming the database connection
    """
    def _insert_batch():
        total_inserted = 0
        for i in range(0, len(data_list), batch_size):
            batch = data_list[i:i + batch_size]
            
            for item_data in batch:
                item = model_class()
                for key, value in item_data.items():
                    # Skip ID field if not preserving IDs to let database auto-generate
                    if key == 'id' and not preserve_ids:
                        continue
                    setattr(item, key, value)
                db.session.add(item)
            
            db.session.flush()
            total_inserted += len(batch)
            logging.info(f"Inserted {len(batch)} {model_class.__name__} records (total: {total_inserted})")
        
        return total_inserted
    
    return safe_db_operation(_insert_batch)

def clear_table_safe(model_class, preserve_condition=None):
    """
    Safely clear a table with optional preservation condition
    """
    def _clear():
        if preserve_condition:
            model_class.query.filter(~preserve_condition).delete()
        else:
            model_class.query.delete()
        db.session.flush()
        return True
    
    return safe_db_operation(_clear)