alembic init packages/shared/database/migrations
cd packages && alembic -c shared/database/migrations/alembic.ini revision --autogenerate -m "first commit"