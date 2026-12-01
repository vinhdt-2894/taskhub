# taskhub

## Auth tests

Use a PostgreSQL test database and run the migrations before starting the suite.

```sh
python -m pip install -r requirements-dev.txt
export TEST_DATABASE_URL=postgresql+psycopg://user:password@127.0.0.1:5432/taskhub_test
DATABASE_URL="$TEST_DATABASE_URL" alembic upgrade head
python -m unittest discover -s tests
```
