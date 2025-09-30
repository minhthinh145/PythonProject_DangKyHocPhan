# scripts/split_models_simple.py
import re
from pathlib import Path

def split_models_simple():
    with open('models.py', 'r', encoding='utf-8') as f:
        content = f.read()
    
    entities_dir = Path('app/domain/entities')
    entities_dir.mkdir(parents=True, exist_ok=True)
    
    # Tạo base.py
    base_content = '''"""
Base imports and class for all entities
"""
from typing import Any, Optional, TYPE_CHECKING
import datetime
import decimal
import uuid

from sqlalchemy import ARRAY, Boolean, CheckConstraint, Column, Computed, Date, DateTime, ForeignKeyConstraint, Index, Integer, Numeric, PrimaryKeyConstraint, REAL, String, Table, Text, Time, UniqueConstraint, Uuid, text
from sqlalchemy.dialects.postgresql import INT4RANGE, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

class Base(DeclarativeBase):
    pass
'''
    
    with open(entities_dir / 'base.py', 'w', encoding='utf-8') as f:
        f.write(base_content)
    
    # Pattern để tìm classes
    class_pattern = r'class (\w+)\(.*?\):(.*?)(?=\nclass|\nt_\w+|\Z)'
    classes = re.findall(class_pattern, content, re.DOTALL)
    
    created_files = []
    
    for class_name, class_body in classes:
        file_name = re.sub(r'(?<!^)(?=[A-Z])', '_', class_name).lower()
        
        # Import từ base.py và forward references
        file_content = f'''"""
{class_name} entity
"""
from __future__ import annotations
from typing import TYPE_CHECKING

from .base import Base, Mapped, mapped_column, relationship, uuid, datetime, decimal, text, Uuid, DateTime, String, Integer, Boolean, CheckConstraint, ForeignKeyConstraint, PrimaryKeyConstraint, UniqueConstraint, Index, Date, Text, Numeric, ARRAY, JSONB, REAL, Time, Computed, INT4RANGE

if TYPE_CHECKING:
    from typing import Optional, Any, List

class {class_name}(Base):{class_body}
'''
        
        file_path = entities_dir / f'{file_name}.py'
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(file_content)
        
        created_files.append((class_name, file_name))
        print(f"✅ Created: {file_path}")
    
    # Tạo __init__.py
    init_content = '''"""
Domain entities
"""
'''
    
    for class_name, file_name in created_files:
        init_content += f"from .{file_name} import {class_name}\n"
    
    with open(entities_dir / '__init__.py', 'w', encoding='utf-8') as f:
        f.write(init_content)
    
    print(f"✅ Created: {entities_dir / '__init__.py'}")
    print(f"🎉 Successfully created {len(created_files)} entities!")

if __name__ == "__main__":
    split_models_simple()