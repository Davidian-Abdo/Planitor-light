
# directory_tree_ascii.py

ASCII_TREE = """
planitor_prototype/
├── app.py
├── requirements.txt   
├── reporting.py  
│
├── components/               
│     │      
│     ├── data_tables/     
│     │     ├── tasks_table.py           
│     │     ├──workers_table.py
│     │     └── equipments_table.py
│     └── navigation/      
│           ├── header.py 
│           ├── ptoject_selector.py          
│           └── sidebare.py
│           
├── defaults/              
│        ├── tasks.py  
│        ├── resources.py   #a model used in scheduler for duration
│        ├── configs.py     
│        └── domain_models.py
│       
├── planning_engine/              
│     ├── scheduler.py    #core engin of scheduling
│     ├── floor_utils.py    #core engin of scheduling
│     ├── duration.py   #a model used in scheduler for duration
│     ├── calendar.py     #a model used in scheduler for calendar
│     ├── resources.py   #a model used in scheduler resources calculation 
│     ├── CPM.py         #a model used in scheduler for  critical path method
│     └── task_generator.py #générâtes tasks per zone per floor base on user's configuration
│           
│      
│   
├── monitoring_pages/              
│          ├── progress_monitoring.py           
│          └── performance_dashboard.py
│
├── services/ 
│         ├── error_handler.py
│         ├── session_state_manager.py   
│         ├── template_service.py         
│         └── project_manager.py
│   
├── scheduling_pages/               
│          ├── template_manager.py    #users displays his uploaded data or displayes defaults data
│          ├── generate_schedule.py  #user upoads his data (excels) and générâtes schedule            
│          ├── zone_sequence_tab.py     #users defines a zones sequencing per discipline           
│          └── project_setup.py    #users configures zones and floors of project          
│  
└──  utils/               
          ├── excel_utils.py
          ├── validation.py
          ├── template_utils.py
          ├── file_utils.py
          └── load_defauts.py
"""
