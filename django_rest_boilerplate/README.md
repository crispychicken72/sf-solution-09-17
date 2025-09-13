# Overview
Just wanted to document my steps for creating this project and the overall solution

Create the virtual environment via: "python -m venv venv"
Activate the virtual environment: "source venv/Scripts/activate" if on PC or the following if mac "source venv/bin/activate" 
created a django project: "django-admin startproject simonssolution"
create your apps in the project: "python manage.py startapp <app_name>"



# Overall process
I used a regex to format the database stuff in a single file. 

regex used: [ \t]+
And then I loaded that in the application on bootup. If this was available via an endpoint we could fetch it on startup too. 