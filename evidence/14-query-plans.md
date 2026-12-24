# EXPLAIN ANALYZE для практики № 14

PostgreSQL, отдельная база со схемой практики № 2 и 60 000 дополнительных задач. Замеры относятся к этому набору и запуску. Каждый индекс временно исключён из плана в транзакции с откатом.

## Очередь по статусу и сроку

```sql
SELECT * FROM tasks WHERE status_code = 'review' ORDER BY due_on, task_id LIMIT 10;
```

До

```text
Limit  (cost=13.03..75.66 rows=10 width=206) (actual time=14.391..14.393 rows=10.00 loops=1)
  Buffers: shared hit=150 read=929 dirtied=161 written=160
  ->  Incremental Sort  (cost=13.03..4321.83 rows=688 width=206) (actual time=14.390..14.390 rows=10.00 loops=1)
        Sort Key: due_on, task_id
        Presorted Key: due_on
        Full-sort Groups: 1  Sort Method: quicksort  Average Memory: 26kB  Peak Memory: 26kB
        Buffers: shared hit=150 read=929 dirtied=161 written=160
        ->  Index Scan using idx_tasks_due_on on tasks  (cost=0.29..4302.95 rows=688 width=206) (actual time=2.454..14.362 rows=12.00 loops=1)
              Filter: ((status_code)::text = 'review'::text)
              Rows Removed by Filter: 904
              Index Searches: 1
              Buffers: shared hit=150 read=929 dirtied=161 written=160
Planning:
  Buffers: shared hit=92 read=34 dirtied=1
Planning Time: 10.672 ms
Execution Time: 14.420 ms
```

После

```text
Limit  (cost=0.41..13.71 rows=10 width=206) (actual time=0.081..0.379 rows=10.00 loops=1)
  Buffers: shared hit=2 read=11 written=1
  ->  Index Scan using idx_tasks_status_due_id on tasks  (cost=0.41..915.16 rows=688 width=206) (actual time=0.080..0.377 rows=10.00 loops=1)
        Index Cond: ((status_code)::text = 'review'::text)
        Index Searches: 1
        Buffers: shared hit=2 read=11 written=1
Planning:
  Buffers: shared hit=16 read=10 dirtied=3
Planning Time: 2.270 ms
Execution Time: 0.402 ms
```

## Сроки внутри проекта

```sql
SELECT * FROM tasks WHERE project_id = 1 ORDER BY due_on, task_id LIMIT 10;
```

До

```text
Limit  (cost=13.72..14.77 rows=10 width=206) (actual time=1.854..1.856 rows=10.00 loops=1)
  Buffers: shared read=153 written=5
  ->  Incremental Sort  (cost=13.72..6358.00 rows=60004 width=206) (actual time=1.854..1.854 rows=10.00 loops=1)
        Sort Key: due_on, task_id
        Presorted Key: due_on
        Full-sort Groups: 1  Sort Method: top-N heapsort  Average Memory: 26kB  Peak Memory: 26kB
        Pre-sorted Groups: 1  Sort Method: top-N heapsort  Average Memory: 26kB  Peak Memory: 26kB
        Buffers: shared read=153 written=5
        ->  Index Scan using idx_tasks_due_on on tasks  (cost=0.29..4302.95 rows=60004 width=206) (actual time=0.052..1.775 rows=151.00 loops=1)
              Filter: (project_id = 1)
              Index Searches: 1
              Buffers: shared read=153 written=5
Planning:
  Buffers: shared hit=3 read=7
Planning Time: 1.074 ms
Execution Time: 1.875 ms
```

После

```text
Limit  (cost=0.41..1.15 rows=10 width=206) (actual time=0.131..0.246 rows=10.00 loops=1)
  Buffers: shared read=16
  ->  Index Scan using idx_tasks_project_due_id on tasks  (cost=0.41..4399.85 rows=60004 width=206) (actual time=0.130..0.244 rows=10.00 loops=1)
        Index Cond: (project_id = 1)
        Index Searches: 1
        Buffers: shared read=16
Planning:
  Buffers: shared hit=15 read=8 dirtied=3
Planning Time: 2.101 ms
Execution Time: 0.266 ms
```

## Фильтр по автору

```sql
SELECT * FROM tasks WHERE author_id = 2 ORDER BY task_id LIMIT 10;
```

До

```text
Limit  (cost=0.29..0.70 rows=10 width=206) (actual time=0.621..0.623 rows=10.00 loops=1)
  Buffers: shared read=6 dirtied=2
  ->  Index Scan using tasks_pkey on tasks  (cost=0.29..2457.03 rows=60006 width=206) (actual time=0.620..0.622 rows=10.00 loops=1)
        Filter: (author_id = 2)
        Rows Removed by Filter: 40
        Index Searches: 1
        Buffers: shared read=6 dirtied=2
Planning:
  Buffers: shared hit=3 read=2
Planning Time: 1.144 ms
Execution Time: 0.634 ms
```

После

```text
Limit  (cost=0.29..0.70 rows=10 width=206) (actual time=0.018..0.020 rows=10.00 loops=1)
  Buffers: shared hit=4
  ->  Index Scan using tasks_pkey on tasks  (cost=0.29..2457.03 rows=60006 width=206) (actual time=0.017..0.019 rows=10.00 loops=1)
        Filter: (author_id = 2)
        Rows Removed by Filter: 40
        Index Searches: 1
        Buffers: shared hit=4
Planning:
  Buffers: shared hit=18 read=2
Planning Time: 1.566 ms
Execution Time: 0.036 ms
```
