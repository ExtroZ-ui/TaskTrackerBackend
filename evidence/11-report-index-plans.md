# Практика № 11. Проверка индексов отчётов

Планы получены в отдельной базе PostgreSQL. Перед проверкой в таблицы проектов, задач и событий временно добавили по 20 000 строк и выполнили ANALYZE. После проверки транзакция с тестовыми записями откатилась.

## idx_projects_created_at

```sql
EXPLAIN (ANALYZE, BUFFERS) SELECT count(*) FROM projects WHERE created_at >= '1910-01-01 00:00+00' AND created_at < '1910-01-05 00:00+00';
```

```text
Aggregate  (cost=8.45..8.46 rows=1 width=8) (actual time=0.131..0.131 rows=1.00 loops=1)
  Buffers: shared read=3 written=1
  ->  Index Only Scan using idx_projects_created_at on projects  (cost=0.29..8.44 rows=4 width=0) (actual time=0.125..0.127 rows=4.00 loops=1)
        Index Cond: ((created_at >= '1910-01-01 04:02:33+04:02:33'::timestamp with time zone) AND (created_at < '1910-01-05 04:02:33+04:02:33'::timestamp with time zone))
        Heap Fetches: 4
        Index Searches: 1
        Buffers: shared read=3 written=1
Planning:
  Buffers: shared hit=18 read=10
Planning Time: 2.106 ms
Execution Time: 0.163 ms
```

## idx_tasks_created_at

```sql
EXPLAIN (ANALYZE, BUFFERS) SELECT count(*) FROM tasks WHERE created_at >= '1910-01-01 00:00+00' AND created_at < '1910-01-05 00:00+00';
```

```text
Aggregate  (cost=8.52..8.53 rows=1 width=8) (actual time=0.233..0.233 rows=1.00 loops=1)
  Buffers: shared read=4
  ->  Index Only Scan using idx_tasks_created_at on tasks  (cost=0.29..8.51 rows=4 width=0) (actual time=0.225..0.227 rows=4.00 loops=1)
        Index Cond: ((created_at >= '1910-01-01 04:02:33+04:02:33'::timestamp with time zone) AND (created_at < '1910-01-05 04:02:33+04:02:33'::timestamp with time zone))
        Heap Fetches: 4
        Index Searches: 1
        Buffers: shared read=4
Planning:
  Buffers: shared hit=37 read=6 written=1
Planning Time: 4.886 ms
Execution Time: 0.261 ms
```

## idx_task_events_completed_at

```sql
EXPLAIN (ANALYZE, BUFFERS) SELECT task_id, min(created_at) FROM task_events WHERE kind = 'status' AND new_value = 'done' AND created_at >= '1910-01-01 00:00+00' AND created_at < '1910-01-05 00:00+00' GROUP BY task_id;
```

```text
GroupAggregate  (cost=10.09..10.11 rows=1 width=16) (actual time=0.188..0.189 rows=1.00 loops=1)
  Group Key: task_id
  Buffers: shared read=4
  ->  Sort  (cost=10.09..10.09 rows=2 width=16) (actual time=0.184..0.184 rows=2.00 loops=1)
        Sort Key: task_id
        Sort Method: quicksort  Memory: 25kB
        Buffers: shared read=4
        ->  Index Only Scan using idx_task_events_completed_at on task_events  (cost=0.29..10.08 rows=2 width=16) (actual time=0.166..0.177 rows=2.00 loops=1)
              Index Cond: ((created_at >= '1910-01-01 04:02:33+04:02:33'::timestamp with time zone) AND (created_at < '1910-01-05 04:02:33+04:02:33'::timestamp with time zone))
              Heap Fetches: 2
              Index Searches: 1
              Buffers: shared read=4
Planning:
  Buffers: shared hit=37 read=14
Planning Time: 3.261 ms
Execution Time: 0.220 ms
```
