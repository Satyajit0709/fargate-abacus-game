FROM postgres:15.4

# Copy database schema with proper permissions
COPY --chown=postgres:postgres schema/database_schema.sql /docker-entrypoint-initdb.d/

ENV POSTGRES_DB=abacus_game
ENV POSTGRES_USER=postgres
ENV POSTGRES_PASSWORD=password123

EXPOSE 5432
