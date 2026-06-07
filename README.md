# Pagila SQL Tasks

This repository contains SQL queries for the [Pagila](https://github.com/devrimgunduz/pagila) demo database.

## Task list

1. Output the number of movies in each category, sorted descending.
2. Output the 10 actors whose movies rented the most, sorted in descending order.
3. Output the category of movies on which the most money was spent.
4. Print the names of movies that are not in the inventory. Write a query without using the `IN` operator.
5. Output the top 3 actors who have appeared the most in movies in the **Children** category. If several actors have the same number of movies, output all of them.
6. Output cities with the number of active and inactive customers (`customer.active = 1` means active). Sort by the number of inactive customers in descending order.
7. Output the category of movies that have the highest number of total rental hours:
   - for cities whose name starts with the letter `a`
   - for cities that contain `-`

## Files

- `pagila_queries_with_descriptions.sql` — all queries with comments that explain each task.
- `README.md` — short description of the assignment.

## How to run

1. Ensure you have a PostgreSQL instance with the Pagila database loaded.
2. Execute the script
```bash
type pagila_queries_with_descriptions.sql | docker exec -i pagila psql -U postgres -d postgres
```
## Notes
- Query 4 uses `NOT EXISTS` instead of `IN`.
