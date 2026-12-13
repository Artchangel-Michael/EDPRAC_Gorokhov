# tenantdesk — учебная практика, вариант 26

Система регистрации и планирования заявок арендаторов коммерческой недвижимости. Учебный стенд для Windows + WSL2 (Ubuntu), Python 3.12, PostgreSQL 17, Docker Compose, Ansible, nginx.

## Важное о происхождении

Это реконструкция проекта по отчёту, а не исходный репозиторий автора. Фрагменты алгоритмов, SQL-схема, представления, Compose и плейбук взяты из приложений отчёта, недостающий код и обезличенные CSV созданы заново. Число записей и сводные результаты планирования совпадают с описанием: 42 заявки, 28 открытых, 3 дубликата, 21 назначение, 3 ожидают согласия, 1 передаётся подрядчику. Отдельные приоритеты, сроки, исполнители, статистика просрочек и история могут отличаться. Тестов 17, не 58. Измерения CPU из отчёта не воспроизводились; команда energy использует параметры из отчёта как исходные допущения. Скрипт loadtest.py измеряет сценарий чтения (4 GET), не регистрацию. Данные в CSV вымышленные, без реальных персональных данных. Стенд локальный, без пользовательской аутентификации, не предназначен для публикации в интернете.

## 1. Запуск в Ubuntu (WSL)

Всё выполнять внутри Ubuntu; Docker Desktop должен быть запущен с WSL integration. Распаковать архив в Linux, например в `~/projects/practice_gorokhov`.

```bash
cd ~/projects/practice_gorokhov/component
uv sync
uv run pytest -q
uv run tenantdesk plan
uv run tenantdesk energy
uv run tenantdesk seed-sql > ../infra/sql/02_seed.sql
cd ..
```

`uv sync` создаст `uv.lock` и `.venv`. Последняя команда в component генерирует SQL из CSV; готовый SQL также включён в архив.

## 2. Развёртывание

```bash
uvx --from ansible-core ansible-playbook -i infra/ansible/inventory.ini infra/ansible/deploy.yml
cd infra
docker compose ps
curl -fsS http://127.0.0.1:8081/health
curl -fsS http://127.0.0.1:8081/plan | python3 -m json.tool
```

Пароль создаётся автоматически. Время зафиксировано на 07.12.2026 08:00 для учебного сценария. Запуск второго раза из корня проекта проверяет повторяемость Ansible. Если порт 8081 занят, остановить конфликтующий сервис или согласованно изменить порт в compose, плейбуке и командах.

## 3. Проверки PostgreSQL и API

Из каталога infra, на чистом стенде:

```bash
docker compose exec -T db psql -U tenantdesk -d tenantdesk -f /docker-entrypoint-initdb.d/queries/q1_overdue.sql
docker compose exec app tenantdesk plan
docker compose exec app tenantdesk plan --approve
docker compose exec -T db psql -U tenantdesk -d tenantdesk -f /docker-entrypoint-initdb.d/queries/q2_load.sql
docker compose exec db psql -U tenantdesk -d tenantdesk
```

В psql:

```sql
SET ROLE technician_ro;
SELECT * FROM technician_task WHERE technician = 'Т-02' ORDER BY starts_at;
SELECT code FROM tenant LIMIT 1;
RESET ROLE;
\q
```

Вторая SELECT должна вернуть отказ доступа. После утверждения `/plan` показывает оставшуюся очередь, а не уже утверждённые работы.

```bash
curl -s -X POST http://127.0.0.1:8081/requests -H 'Content-Type: application/json' -d '{"unit":"С-202","category":"PLUMB","channel":"портал"}'
curl -s http://127.0.0.1:8081/requests/229
curl -i -X POST http://127.0.0.1:8081/requests -H 'Content-Type: application/json' -d '{"unit":"С-999","category":"LEAK"}'
curl -s http://127.0.0.1:8081/metrics
```

Номер 229 верен только для первого нового обращения на исходной базе. Повторные POST меняют данные.

## 4. Балансировка и резервное копирование

```bash
for i in {1..6}; do curl -s -o /dev/null -w '%{http_code} %header{x-upstream}\n' http://127.0.0.1:8081/health; done
docker stop tenantdesk-app-2
for i in {1..6}; do curl -s -o /dev/null -w '%{http_code} %header{x-upstream}\n' http://127.0.0.1:8081/health; done
docker start tenantdesk-app-2
docker compose exec -T db pg_dump -U tenantdesk -Fc tenantdesk > tenantdesk.dump
docker compose exec db createdb -U tenantdesk restore_check
docker compose exec -T db pg_restore -U tenantdesk -d restore_check < tenantdesk.dump
docker compose exec db psql -U tenantdesk -d restore_check -c 'SELECT count(*) FROM service_request;'
```

Повторная проверка восстановления потребует новой базы либо удаления только проверочной базы. Не удаляйте основную базу.

## 5. Практикум Linux и измерения

Из корня:

```bash
bash infra/linux_lab.sh
python3 infra/loadtest.py --idle 120 --count 600 --workers 8
```

Для получения части протоколов до утверждения плана и регистрации новых заявок:

```bash
bash infra/collect_evidence.sh
```

Не подменять фактические результаты данными отчёта. Скрипт не удаляет существующую БД. Для полного сброса учебного стенда (УДАЛЯЕТ все данные PostgreSQL этого проекта) из infra: `docker compose down -v` и затем снова плейбук из корня. Используйте только если данные точно не нужны.

## 6. GitHub

Из корня проекта после `uv sync`:

```bash
git init -b main
git config user.name "Gorokhov M. A."
git config user.email "YOUR_EMAIL"
git add .
git status
git commit -m "Implement tenantdesk training project"
```

В GitHub создать пустой репозиторий `practice_gorokhov` без README, затем:

```bash
git remote add origin https://github.com/YOUR_LOGIN/practice_gorokhov.git
git push -u origin main
```

Для HTTPS используйте авторизацию GitHub (не пароль аккаунта). Не публикуйте `.env`, `.secrets`, дампы, виртуальные окружения. `.gitignore` уже включён; проверяйте `git status`. Ссылка на собственный репозиторий вставляется в приложение Д.
