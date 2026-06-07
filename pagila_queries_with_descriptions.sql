-- Pagila SQL tasks
-- Database: Pagila (PostgreSQL)
-- Run this file in pgAdmin Query Tool or with psql:
--   psql -U postgres -d pagila -f pagila_queries_with_descriptions.sql

\set ON_ERROR_STOP on

-- 1. Output the number of movies in each category, sorted descending.
SELECT
    c.name AS category,
    COUNT(fc.film_id) AS movie_count
FROM category c
JOIN film_category fc ON fc.category_id = c.category_id
GROUP BY c.name
ORDER BY movie_count DESC;

-- 2. Output the 10 actors whose movies rented the most, sorted in descending order.
SELECT
    a.first_name,
    a.last_name,
    COUNT(r.rental_id) AS rental_count
FROM actor a
JOIN film_actor fa ON fa.actor_id = a.actor_id
JOIN inventory i ON i.film_id = fa.film_id
JOIN rental r ON r.inventory_id = i.inventory_id
GROUP BY a.actor_id, a.first_name, a.last_name
ORDER BY rental_count DESC, a.last_name, a.first_name
LIMIT 10;

-- 3. Output the category of movies on which the most money was spent.
SELECT
    c.name AS category,
    SUM(p.amount) AS total_spent
FROM payment p
JOIN rental r ON r.rental_id = p.rental_id
JOIN inventory i ON i.inventory_id = r.inventory_id
JOIN film_category fc ON fc.film_id = i.film_id
JOIN category c ON c.category_id = fc.category_id
GROUP BY c.name
ORDER BY total_spent DESC, c.name
LIMIT 1;

-- 4. Print the names of movies that are not in the inventory.
--    Query written without using the IN operator.
SELECT
    f.title
FROM film f
WHERE NOT EXISTS (
    SELECT 1
    FROM inventory i
    WHERE i.film_id = f.film_id
)
ORDER BY f.title;

-- 5. Output the top 3 actors who have appeared the most in movies in the “Children” category.
--    If several actors have the same number of movies, output all of them.
WITH actor_children AS (
    SELECT
        a.actor_id,
        a.first_name,
        a.last_name,
        COUNT(DISTINCT fa.film_id) AS movie_count
    FROM actor a
    JOIN film_actor fa ON fa.actor_id = a.actor_id
    JOIN film_category fc ON fc.film_id = fa.film_id
    JOIN category c ON c.category_id = fc.category_id
    WHERE c.name = 'Children'
    GROUP BY a.actor_id, a.first_name, a.last_name
),
ranked AS (
    SELECT
        *,
        DENSE_RANK() OVER (ORDER BY movie_count DESC) AS rnk
    FROM actor_children
)
SELECT
    first_name,
    last_name,
    movie_count
FROM ranked
WHERE rnk <= 3
ORDER BY movie_count DESC, last_name, first_name;

-- 6. Output cities with the number of active and inactive customers
--    (active - customer.active = 1). Sort by the number of inactive customers in descending order.
SELECT
    ci.city,
    SUM(CASE WHEN cu.active = 1 THEN 1 ELSE 0 END) AS active_customers,
    SUM(CASE WHEN cu.active = 0 THEN 1 ELSE 0 END) AS inactive_customers
FROM city ci
LEFT JOIN address a ON a.city_id = ci.city_id
LEFT JOIN customer cu ON cu.address_id = a.address_id
GROUP BY ci.city_id, ci.city
ORDER BY inactive_customers DESC, ci.city;

-- 7. Output the category of movies that have the highest number of total rental hours
--    in the city (customer.address_id in this city) and that start with the letter “a”.
--    Do the same for cities that have a “-” in them.
--    One query returns both groups.
WITH city_groups AS (
    SELECT 'starts_with_a' AS city_group, ci.city_id, ci.city
    FROM city ci
    WHERE ci.city ILIKE 'a%'

    UNION ALL

    SELECT 'has_hyphen' AS city_group, ci.city_id, ci.city
    FROM city ci
    WHERE ci.city LIKE '%-%'
),
category_totals AS (
    SELECT
        cg.city_group,
        cg.city,
        c.name AS category,
        SUM(f.rental_duration) AS total_rental_duration
    FROM city_groups cg
    JOIN address a ON a.city_id = cg.city_id
    JOIN customer cu ON cu.address_id = a.address_id
    JOIN rental r ON r.customer_id = cu.customer_id
    JOIN inventory i ON i.inventory_id = r.inventory_id
    JOIN film f ON f.film_id = i.film_id
    JOIN film_category fc ON fc.film_id = f.film_id
    JOIN category c ON c.category_id = fc.category_id
    GROUP BY cg.city_group, cg.city, c.name
),
ranked AS (
    SELECT
        *,
        DENSE_RANK() OVER (
            PARTITION BY city_group, city
            ORDER BY total_rental_duration DESC
        ) AS rnk
    FROM category_totals
)
SELECT
    city_group,
    city,
    category,
    total_rental_duration
FROM ranked
WHERE rnk = 1
ORDER BY city_group, city, category;
