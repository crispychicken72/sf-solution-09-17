# Notes
This was quite the project. I clearly did not have enough time to do this as this is not nearly as polished as I would like. I did as much as I could while juggling my other responsibilities. I really wanted to add pytests but I just did not have the time. I tried to focus all my efforts on the backend. 


# Instructions to run
* Create the virtual environment via: "python -m venv venv"
* Activate the virtual environment: "source venv/Scripts/activate" if on PC or the following if mac "source venv/bin/activate" 
* perform a pip install for the backend
* cp .env.example .env
* make sure to make any necessary changes
NUCLEOTIDE_ID_DJANGO=30271926
NUCLEOTIDE_ID_CLI=224589800
DJANGO_SECRET_KEY=django-insecure-sez)u8t82un71!q87w!6z4erck-qu(%ft93)&ozi8q6m!*bb3l
REDIS_URL=redis://localhost:6379/0
CELERY_MAX_RETRIES=5
CELERY_FETCH_DELAY_SECONDS=60
CACHE_TIMEOUT_SECONDS=600
MAX_REGEX_PATTERN_LENGTH=100
CACHE_TTL_SECONDS=1200
CACHE_LOCK_KEY=NUCLEOTIDE_FETCH_LOCK
CACHE_LOCK_TIMEOUT=120 # NOTE this should be set to longer than how long you expect the fetch task to be working
CELERY_WORKER=False
CHUNK_SIZE=1_000_000 # size of chunk
CHUNK_OVERLAP_SIZE=100 # keep some overlap at the end of each chunk
FILE_READ_CHUNK_SIZE=1000 # how many indexes to load into memory from the file at a time and to run processing on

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

this will give you a response of:
{
    "status": "Regex processing started",
    "task_id": "f794712b-adca-412f-9f32-27fd4f0fce68"
}

where the task_id you need to provide to the GET endpoint like so:

GET /api/v1/nucleotide-sequence/regex-result/091cb76a-7e4f-4755-9e82-7bbbc5b2d8f6?page=1&per_page=10
Host: 127.0.0.1:8000
Content-Type: application/json
Content-Length: 95

where page is the current pagination of the result and per_page is how many are show on each pagination


* You can also hit the endpoint via the cli but note the cli is hardcoded to have the nucleotide of 224589800 and you can change it at "cli/entrez_cli.py"
  * The result of the cli is an output that is specified via an argument
  * python django_rest_boilerplate/cli/entrez_cli.py -p "CCCCC|ATAAAA" -o foo.txt
  * NOTE: you must have the docker containers running via docker-compose



Industry standard for a CLI tool:
It’s usually single-invocation, non-interactive.

Users pass arguments or flags when running it.

Output is printed or written to a file, then the program exits.

# Overview
Just wanted to document my steps for creating this project and the overall solution

This solution for the backend is as follows. We have the django application start. The user hits the backend with a post request specifying which nucleotide they want and regex they want to apply to the nucleotide. The backend will check if it has it in the cache which is a file on the backend filesystem. If it does not have it then will have a celery worker go get the data and will return back to the user to try again soon. This worker will continue to work to get the response data from the api and it is read chunk at a time where each chunk is then given to a worker to write to an output directory. 

Possibly room for improvement is to have each chunk worker save to a tmp folder and then merge all the tmp files together to make the resulting file.

The user then hits the POST again or maybe hits the POST and there is already cache. In this case we take chunks of the cached sequence at a time and give the regex and the chunk to celery workers to check if there is a match and if there is to put them in a task match result file.

Once everything is done the result is given back to the user in a paginated matter or all at once.


## Requirements

- Python 3.12+
- Django
- Celery
- Redis (required as Celery broker)
- Other Python packages listed in `requirements.txt`
- venv
