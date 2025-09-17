# Instructions to run
* docker-compose build
* docker-compose up
  * or docker-compose up -d if you want to run detached
* then you can hit the endpoint via Postman if you'd like:

POST http://127.0.0.1:8000/api/v1/nucleotide-sequence/30271926/regex-match HTTP/1.1
Host: 127.0.0.1:8000
Content-Type: application/json
Content-Length: 95

{
    "regex_pattern": "CCCCC|ATAAAA",
    "flags": {
        "global_match": true
    }
}

the path is /api/v1/nucleotide-sequence/<nucleotide_id>/regex-match


* You can also hit the endpoint via the cli but note the cli is hardcoded to have the nucleotide of 224589800 and you can change it at "cli/entrez_cli.py"
  * The result of the cli is an output that is specified via an argument
  * python django_rest_boilerplate/cli/entrez_cli.py -p "CCCCC|ATAAAA" -o foo.txt
  * NOTE: you must have the docker containers running via docker-compose


Industry standard for a CLI tool:
It’s usually single-invocation, non-interactive.

Users pass arguments or flags when running it.

Output is printed or written to a file, then the program exits.

adding the caching logic definitely makes this project more complicated but I want to showcase my thought in each edge case

# Overview
Just wanted to document my steps for creating this project and the overall solution

Create the virtual environment via: "python -m venv venv"
Activate the virtual environment: "source venv/Scripts/activate" if on PC or the following if mac "source venv/bin/activate" 
created a django project: "django-admin startproject simonssolution"
create your apps in the project: "python manage.py startapp <app_name>"


cp .env.example .env

## Requirements

- Python 3.12+
- Django
- Celery
- Redis (required as Celery broker)
- Other Python packages listed in `requirements.txt`

## Redis Setup

1. Install Redis:
   - macOS: `brew install redis`
   - Ubuntu/Debian: `sudo apt install redis-server`
   - Windows: Use WSL or a precompiled Redis package

2. Start Redis:
   ```bash
   redis-server


# Overall process
I used a regex to format the database stuff in a single file. 

regex used: [ \t]+
And then I loaded that in the application on bootup. If this was available via an endpoint we could fetch it on startup too. 
