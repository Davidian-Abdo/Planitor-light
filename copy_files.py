import os
def assemble_files(file_paths, output_file):
    """
    Reads content from each file in file_paths and writes them sequentially
    into output_file with headers indicating the source file.
    
    :param file_paths: List of file paths to copy
    :param output_file: Path to the assembled output file
    """
    with open(output_file, 'w', encoding='utf-8') as out_f:
        for path in file_paths:
            if not os.path.exists(path):
                print(f"⚠️ File not found: {path}")
                continue

            out_f.write(f"\n\n# ====== Begin of {path} ======\n\n")
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
                out_f.write(content)
            out_f.write(f"\n\n# ====== End of {path} ======\n\n")
    
    print(f"✅ All files assembled into {output_file}")


if __name__ == "__main__":
    # Example usage:
    files_to_copy = ["app.py",
        "scheduling_pages/Generate_schedule.py",
         "scheduling_pages/template_manager.py",
         "scheduling_pages/project_setup.py",
         "planning_engine/scheduler.py",
         "planning_engine/floor_utils.py",
         "defaults/tasks.py",
         "defaults/resources.py",
         "defaults/domain_models.py",
         "utils/file_utils.py",
         "utils/load_defaults.py",
         "utils/excel_utils.py",
         "utils/template_utils.py",
         "utils/validation.py",
         "services/session_state_manager.py",
         "services/project_manager.py",
         "services/template_service.py"
    ]
    assemble_files(files_to_copy, "assembled_code1.txt")