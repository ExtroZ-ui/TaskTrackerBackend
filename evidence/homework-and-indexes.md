# Дополнительная проверка практик № 2, № 5 и № 6

SQL-скрипт из практики № 2 успешно заполнил пустую тестовую базу.

| Таблица           | Строк |
| ----------------- | ----- |
| `app_users`       | 10    |
| `projects`        | 10    |
| `project_members` | 20    |
| `tasks`           | 20    |
| `task_comments`   | 20    |
| `task_statuses`   | 4     |

## Дополнительная коллекция Postman

Newman выполнил 8 запросов и 18 проверок.

| Сценарий                                 | HTTP |
| ---------------------------------------- | ---- |
| Комментарии • выборка с метаданными      | 200  |
| Комментарии • поиск по тексту и дате     | 200  |
| Комментарии • поиск по имени автора      | 200  |
| Комментарии • фильтры по задаче и автору | 200  |
| Комментарии • валидация сортировки       | 400  |
| Статистика • агрегация по проектам       | 200  |
| Комментарии • фильтрация по проекту      | 200  |
| Статистика • общий итог тестового набора | 200  |

## EXPLAIN ANALYZE

В плане запросов PostgreSQL использовал все три добавленных индекса. Перед замером к тестовой базе временно добавил по 20 000 строк в таблицы проектов, задач и комментариев и обновил статистику.

```sql
EXPLAIN (ANALYZE, BUFFERS) SELECT project_id FROM projects WHERE timezone('UTC', created_at)::date = date '1910-01-01';
```

```text
Index Scan using idx_projects_created_utc_day on projects  (cost=0.29..8.30 rows=1 width=8) (actual time=0.042..0.042 rows=1.00 loops=1)
  Index Cond: ((timezone('UTC'::text, created_at))::date = '1910-01-01'::date)
  Index Searches: 1
  Buffers: shared read=3
Planning:
  Buffers: shared hit=19 read=6
Planning Time: 2.960 ms
Execution Time: 0.057 ms
```

```sql
EXPLAIN (ANALYZE, BUFFERS) SELECT task_id FROM tasks WHERE due_on BETWEEN date '1910-01-01' AND date '1910-01-03';
```

```text
Index Scan using idx_tasks_due_on on tasks  (cost=0.29..8.44 rows=3 width=8) (actual time=0.047..0.048 rows=3.00 loops=1)
  Index Cond: ((due_on >= '1910-01-01'::date) AND (due_on <= '1910-01-03'::date))
  Index Searches: 1
  Buffers: shared read=3
Planning:
  Buffers: shared hit=53 read=8 written=2
Planning Time: 5.990 ms
Execution Time: 0.062 ms
```

```sql
EXPLAIN (ANALYZE, BUFFERS) SELECT comment_id FROM task_comments WHERE author_id = (SELECT author_id FROM tasks ORDER BY task_id LIMIT 1) AND timezone('UTC', created_at)::date = date '1910-01-01';
```

```text
Index Scan using idx_task_comments_author_utc_day on task_comments  (cost=0.62..8.64 rows=1 width=8) (actual time=0.145..0.146 rows=1.00 loops=1)
  Index Cond: ((author_id = (InitPlan expr_1).col1) AND ((timezone('UTC'::text, created_at))::date = '1910-01-01'::date))
  Index Searches: 1
  Buffers: shared read=6
  InitPlan expr_1
    ->  Limit  (cost=0.29..0.33 rows=1 width=16) (actual time=0.065..0.065 rows=1.00 loops=1)
          Buffers: shared read=3
          ->  Index Scan using tasks_pkey on tasks  (cost=0.29..835.59 rows=20020 width=16) (actual time=0.064..0.064 rows=1.00 loops=1)
                Index Searches: 1
                Buffers: shared read=3
Planning:
  Buffers: shared hit=35 read=3
Planning Time: 2.963 ms
Execution Time: 0.173 ms
```
