#!/usr/bin/env python3
"""
Fix Python 3.9 compatibility by replacing | Union syntax with Optional/Union from typing.
"""

import re
from pathlib import Path

def fix_file(filepath: Path):
    """Fix type annotations in a single file."""
    content = filepath.read_text()
    original = content
    
    # Check if file already imports Optional or Union
    has_optional = 'from typing import' in content and 'Optional' in content
    has_union = 'from typing import' in content and 'Union' in content
    
    needs_optional = False
    needs_union = False
    
    # Fix return type annotations: -> Type | None
    return_pipe_none_pattern = r'->\s*(\w+(?:\[[\w\[\], ]+\])?)\s*\|\s*None'
    if re.search(return_pipe_none_pattern, content):
        needs_optional = True
        content = re.sub(return_pipe_none_pattern, r'-> Optional[\1]', content)
    
    # Fix parameter type annotations: : Type | None
    param_pipe_none_pattern = r': (\w+(?:\[[\w\[\], ]+\])?)\s*\|\s*None'
    if re.search(param_pipe_none_pattern, content):
        needs_optional = True
        content = re.sub(param_pipe_none_pattern, r': Optional[\1]', content)
    
    # Fix return type unions: -> Type1 | Type2 (where Type2 is not None)
    return_pipe_union_pattern = r'->\s*(\w+(?:\[[\w\[\], ]+\])?)\s*\|\s*(\w+(?:\[[\w\[\], ]+\])?)'
    return_unions = re.findall(return_pipe_union_pattern, content)
    for type1, type2 in return_unions:
        if type2 != 'None':
            needs_union = True
            content = re.sub(
                rf'->\s*{re.escape(type1)}\s*\|\s*{re.escape(type2)}',
                f'-> Union[{type1}, {type2}]',
                content
            )
    
    # Fix parameter type unions: : Type1 | Type2 (where Type2 is not None)
    param_pipe_union_pattern = r': (\w+(?:\[[\w\[\], ]+\])?)\s*\|\s*(\w+(?:\[[\w\[\], ]+\])?)'
    param_unions = re.findall(param_pipe_union_pattern, content)
    for type1, type2 in param_unions:
        if type2 != 'None':
            needs_union = True
            content = re.sub(
                rf': {re.escape(type1)}\s*\|\s*{re.escape(type2)}',
                f': Union[{type1}, {type2}]',
                content
            )
    
    # Add imports if needed
    if needs_optional or needs_union:
        # Find existing typing imports
        typing_import_match = re.search(r'^from typing import (.+)$', content, re.MULTILINE)
        
        if typing_import_match:
            # Add to existing imports
            existing_imports = typing_import_match.group(1)
            new_imports = []
            
            if needs_optional and 'Optional' not in existing_imports:
                new_imports.append('Optional')
            if needs_union and 'Union' not in existing_imports:
                new_imports.append('Union')
            
            if new_imports:
                # Add to the import line
                updated_imports = existing_imports.rstrip() + ', ' + ', '.join(new_imports)
                content = content.replace(
                    f'from typing import {existing_imports}',
                    f'from typing import {updated_imports}'
                )
        else:
            # Add new typing import after other imports
            import_section_end = 0
            for i, line in enumerate(content.split('\n')):
                if line.startswith('import ') or line.startswith('from '):
                    import_section_end = i + 1
            
            if import_section_end > 0:
                lines = content.split('\n')
                new_imports = []
                if needs_optional:
                    new_imports.append('Optional')
                if needs_union:
                    new_imports.append('Union')
                
                import_line = f'from typing import {", ".join(new_imports)}'
                lines.insert(import_section_end, import_line)
                content = '\n'.join(lines)
    
    # Only write if changed
    if content != original:
        filepath.write_text(content)
        return True
    return False

def main():
    """Fix all Python files in src/."""
    src_dir = Path(__file__).parent / 'src'
    
    fixed_files = []
    for py_file in src_dir.rglob('*.py'):
        if fix_file(py_file):
            fixed_files.append(py_file)
            print(f"✓ Fixed {py_file.relative_to(src_dir)}")
    
    print(f"\n✅ Fixed {len(fixed_files)} files")

if __name__ == '__main__':
    main()
