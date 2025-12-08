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
         "scheduling_pages/project_setup.py",
         "scheduling_pages/template_manager.py",
         "scheduling_pages/generate_schedule.py",
         "scheduling_pages/zone_sequence_tab.py",
         "components/navigation/header.py",
         "components/navigation/sidebar.py",
         "components/navigation/project_selector.py",
         "components/data_tables/tasks_table.py",
         "components/data_tables/workers_table.py",
         "components/data_tables/equipments_table.py",
         "services/project_manager.py",
         "services/session_state_manager.py",
         "services/error_handler.py",
         "reporting.py",
         "planning_engine/scheduler.py",
          "planning_engine/task_generator.py",
           "planning_engine/duration.py",
        "planning_engine/resources.py",
         "planning_engine/CPM.py",
          "planning_engine/calendar.py",
          "defaults/tasks.py",
          "defaults/resources.py",
          "defaults/domain_models.py",
          "defaults/configs.py",
          "utils/excel_utils.py",
          "utils/load_defaults.py",
          "utils/template_utils.py",
          "utils/validation.py",
          "utils/file_utils.py",
          "utils/config_manager.py",
          "monitoring_pages/progress_monitoring.py",
          "monitoring_pages/performance_dashboard.py",

    ]
    assemble_files(files_to_copy, "assembled_code1.txt")