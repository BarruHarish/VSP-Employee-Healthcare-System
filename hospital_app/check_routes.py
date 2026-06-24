import os
import re
from app import app

def check_routes():
    # 1. Get all valid endpoints from Flask app
    valid_endpoints = set()
    for rule in app.url_map.iter_rules():
        if rule.endpoint != 'static':
            valid_endpoints.add(rule.endpoint)
            
    print(f"Valid endpoints: {valid_endpoints}")
    
    # 2. Scan all templates for url_for() calls
    template_dir = 'templates'
    broken_references = []
    
    pattern = re.compile(r"url_for\(['\"]([a-zA-Z0-9_]+)['\"]")
    
    for filename in os.listdir(template_dir):
        if not filename.endswith('.html'): continue
        filepath = os.path.join(template_dir, filename)
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
            matches = pattern.findall(content)
            for match in matches:
                if match == 'static': continue
                if match not in valid_endpoints:
                    broken_references.append({'file': filename, 'endpoint': match})
                    
    if not broken_references:
        print("SUCCESS: All url_for references match a valid Flask route!")
    else:
        print("BROKEN ROUTES FOUND:")
        for b in broken_references:
            print(f"File: {b['file']} references missing endpoint: {b['endpoint']}")

if __name__ == '__main__':
    check_routes()
