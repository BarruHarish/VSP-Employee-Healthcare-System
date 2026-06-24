import os

filepath = 'd:/Hospital full stack/hospital_app/app.py'

with open(filepath, 'r') as f:
    content = f.read()

start_marker = "# Verify and inject default accounts"
start_idx = content.find(start_marker)

if start_idx != -1:
    # We want to remove from the start marker until the end of the `with app.app_context():` block.
    # The block ends just before `if __name__ == '__main__':`
    end_marker = "if __name__ == '__main__':"
    end_idx = content.find(end_marker)
    
    if end_idx != -1:
        # Keep everything before start_idx and from end_idx onwards
        new_content = content[:start_idx] + "\\n" + content[end_idx:]
        
        with open(filepath, 'w') as f:
            f.write(new_content)
        print("Removed default account injection successfully.")
    else:
        print("Could not find end marker.")
else:
    print("Default account injection block not found.")
