# scripts/split_models_to_entities.py
import re
import os
from pathlib import Path

def split_models_to_entities():
    # Đọc file models.py
    with open('models.py', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Tạo thư mục entities nếu chưa có
    entities_dir = Path('app/domain/entities')
    entities_dir.mkdir(parents=True, exist_ok=True)
    
    # Extract imports và Base class
    imports_and_base = '''from typing import Any, Optional
import datetime
import decimal
import uuid

from sqlalchemy import ARRAY, Boolean, CheckConstraint, Column, Computed, Date, DateTime, ForeignKeyConstraint, Index, Integer, Numeric, PrimaryKeyConstraint, REAL, String, Table, Text, Time, UniqueConstraint, Uuid, text
from sqlalchemy.dialects.postgresql import INT4RANGE, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

class Base(DeclarativeBase):
    pass

'''
    
    # Pattern để tìm các class definitions
    class_pattern = r'class (\w+)\(.*?\):(.*?)(?=\nclass|\nt_\w+|\Z)'
    table_pattern = r't_(\w+) = Table\((.*?)(?=\n\n|\nclass|\nt_\w+|\Z)'
    
    # Tìm tất cả classes
    classes = re.findall(class_pattern, content, re.DOTALL)
    tables = re.findall(table_pattern, content, re.DOTALL)
    
    created_files = []
    
    # Xử lý các classes
    for class_name, class_body in classes:
        # Convert CamelCase to snake_case cho tên file
        file_name = re.sub(r'(?<!^)(?=[A-Z])', '_', class_name).lower()
        
        # Tạo nội dung file
        file_content = imports_and_base + f'''class {class_name}(Base):{class_body}'''
        
        # Ghi file
        file_path = entities_dir / f'{file_name}.py'
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(file_content)
        
        created_files.append((class_name, file_name))
        print(f"✅ Created: {file_path}")
    
    # Xử lý các Table objects (như t_tro_ly_khoa, t_truong_khoa)
    for table_name, table_body in tables:
        file_name = table_name
        
        # Tạo nội dung file cho Table
        file_content = imports_and_base + f'''t_{table_name} = Table({table_body}'''
        
        # Ghi file
        file_path = entities_dir / f'{file_name}.py'
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(file_content)
        
        created_files.append((f't_{table_name}', file_name))
        print(f"✅ Created: {file_path}")
    
    # Tạo __init__.py để import tất cả entities
    init_content = '''"""
Domain entities - Auto-generated from database models
"""

'''
    
    # Import các classes
    for class_name, file_name in created_files:
        if class_name.startswith('t_'):
            init_content += f"from .{file_name} import {class_name}\n"
        else:
            init_content += f"from .{file_name} import {class_name}\n"
    
    init_content += '''
# Export all entities
__all__ = [
'''
    
    for class_name, _ in created_files:
        init_content += f'    "{class_name}",\n'
    
    init_content += ']\n'
    
    # Ghi __init__.py
    with open(entities_dir / '__init__.py', 'w', encoding='utf-8') as f:
        f.write(init_content)
    
    print(f"✅ Created: {entities_dir / '__init__.py'}")
    print(f"\n🎉 Successfully split {len(created_files)} entities into app/domain/entities/")
    
    # Tạo file summary
    summary_content = f"""# Generated Entities Summary

Total entities created: {len(created_files)}

## Files created:
"""
    
    for class_name, file_name in created_files:
        summary_content += f"- {file_name}.py -> {class_name}\n"
    
    with open(entities_dir / 'README.md', 'w', encoding='utf-8') as f:
        f.write(summary_content)
    
    print(f"✅ Created: {entities_dir / 'README.md'}")

if __name__ == "__main__":
    split_models_to_entities()