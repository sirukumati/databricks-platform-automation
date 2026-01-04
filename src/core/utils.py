import os
import json
class utils:
    @staticmethod
    def convert_to_lowercase(name: str) -> str:
        replacements = {'-': '', '_': ''}
        if name:
            for old, new in replacements.items():
                name = name.replace(old, new)
        else:
            return ''
        return name.lower()
    
    @staticmethod
    def return_notebookpaths() -> list[str]:
        paths = []
        config_path = os.path.join(
            os.getcwd() + "\\src\\config\\const_variables.json")
        with open(config_path, 'r') as file:
            config = json.load(file)
        for path in config["notebooks_directories"]:
            paths.append(path)
        return paths
