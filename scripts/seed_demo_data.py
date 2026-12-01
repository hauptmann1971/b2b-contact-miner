"""Засев демо-данных для скриншотов веб-кабинета.

Зачем: показывать кабинет в портфолио можно только на вымышленных данных.
Реальные email и Telegram чужих компаний публиковать нельзя.

Все домены — на example.com/.org/.net (example.com зарезервирован RFC 2606
под документацию), почты вида info@<домен>, телефоны +7 000 000-00-XX,
телеграмы @demo_*, названия компаний — выдуманные.

Запускать из корня проекта:

    py -3 scripts/seed_demo_data.py --dry-run     # показать план, ничего не писать
    py -3 scripts/seed_demo_data.py --yes         # засеять демо-базу
    py -3 scripts/seed_demo_data.py --purge --yes # очистить таблицы

Работает с той базой, на которую указывает DATABASE_URL. Заводите для неё
отдельную БД, а не боевую: скрипт откажется писать в непустую базу без --force.
"""

from __future__ import annotations

import argparse
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

DEMO_MARKER = "demo-seed-v1"

# (запрос, язык, страна, теги) — правдоподобные B2B-запросы.
KEYWORDS = [
    ("IT-компании Москва", "ru", "RU", ["IT", "разработка", "B2B"]),
    ("стоматологии Казань", "ru", "RU", ["медицина", "клиника"]),
    ("производители мебели Екатеринбург", "ru", "RU", ["мебель", "производство"]),
    ("логистические компании Новосибирск", "ru", "RU", ["логистика", "перевозки"]),
    ("оптовые поставщики стройматериалов", "ru", "RU", ["стройка", "опт"]),
    ("детские центры Санкт-Петербург", "ru", "RU", ["дети", "образование"]),
    ("типографии Краснодар", "ru", "RU", ["полиграфия", "печать"]),
    ("агентства недвижимости Самара", "ru", "RU", ["недвижимость", "риэлт"]),
    ("производство упаковки Нижний Новгород", "ru", "RU", ["упаковка", "производство"]),
    ("клининговые компании Пермь", "ru", "RU", ["клининг", "услуги"]),
]

# (слаг для домена, человеческое название)
COMPANIES = [
    ("severny-veter", "Северный Ветер"),
    ("ulybka", "Улыбка"),
    ("mebel-grad", "Мебель Град"),
    ("trans-logik", "Транс Логик"),
    ("stroy-baza", "Строй База"),
    ("solnyshko", "Солнышко"),
    ("pechat-plus", "Печать Плюс"),
    ("dom-servis", "Дом Сервис"),
    ("upak-pro", "Упак Про"),
    ("chistyi-dom", "Чистый Дом"),
    ("alfa-soft", "Альфа Софт"),
    ("zub-master", "Зуб Мастер"),
    ("inter-mebel", "Интер Мебель"),
    ("gruz-express", "Груз Экспресс"),
    ("kamen-dom", "Камень Дом"),
    ("raduga-detyam", "Радуга Детям"),
    ("cvet-print", "Цвет Принт"),
    ("kvartira-plus", "Квартира Плюс"),
    ("gofra-pak", "Гофра Пак"),
    ("klining-siti", "Клининг Сити"),
    ("data-centr", "Дата Центр"),
    ("orto-dent", "Орто Дент"),
    ("derevo-stil", "Дерево Стиль"),
    ("kargo-lain", "Карго Лайн"),
    ("beton-torg", "Бетон Торг"),
    ("mini-sad", "Мини Сад"),
    ("ofset-servis", "Офсет Сервис"),
    ("rielt-grupp", "Риэлт Групп"),
    ("stretch-pak", "Стрейч Пак"),
    ("uborka-pro", "Уборка Про"),
]

METHODS = ["regex", "json-ld", "llm"]


def _domain(slug: str, index: int) -> str:
    """Поддомен на example.* — заведомо нерабочий адрес."""
    tld = ("example.com", "example.org", "example.net")[index % 3]
    return f"{slug}.{tld}"


def build_dataset(seed: int = 42, now: datetime | None = None) -> dict:
    """Чистый генератор демо-данных: без БД, без сети — удобно тестировать."""
    rng = random.Random(seed)
    # как и в моделях проекта, работаем с наивным UTC
    now = now or datetime.now(timezone.utc).replace(tzinfo=None)

    keywords: list[dict] = []
    search_results: list[dict] = []
    domain_contacts: list[dict] = []
    contacts: list[dict] = []
    crawl_logs: list[dict] = []

    for k_idx, (text, lang, country, tags_pool) in enumerate(KEYWORDS):
        created = now - timedelta(days=rng.randint(1, 9), hours=rng.randint(0, 20))
        keywords.append({
            "key": f"kw-{k_idx}",
            "keyword": text,
            "language": lang,
            "country": country,
            "is_processed": k_idx < 7,
            "last_crawled_at": created + timedelta(minutes=rng.randint(4, 40)),
            "created_at": created,
            "updated_at": created + timedelta(minutes=rng.randint(5, 60)),
        })

        results_count = rng.randint(5, 8)
        for r_idx in range(results_count):
            slug, company = COMPANIES[(k_idx * 3 + r_idx) % len(COMPANIES)]
            domain = _domain(slug, k_idx + r_idx)
            position = r_idx + 1
            sr_key = f"sr-{k_idx}-{r_idx}"
            search_results.append({
                "key": sr_key,
                "keyword_key": f"kw-{k_idx}",
                "url": f"https://{domain}/",
                "title": f"{company} — официальный сайт",
                "snippet": f"{company}: услуги для бизнеса, контакты на сайте.",
                "position": position,
                "is_processed": position <= results_count - 1,
                "raw_search_query": f"{DEMO_MARKER}:{text}",
                "created_at": created + timedelta(minutes=position),
            })

            if position > results_count - 1 or rng.random() < 0.15:
                continue  # часть сайтов не обходилась или не дала контактов

            emails = [f"info@{domain}"]
            if rng.random() < 0.45:
                emails.append(f"sales@{domain}")
            tg = [f"@demo_{slug.replace('-', '_')}"] if rng.random() < 0.55 else []
            phones = [f"+7 000 000-00-{((position + k_idx) % 90) + 10:02d}"] if rng.random() < 0.6 else []
            linkedin = [f"https://linkedin.com/company/{slug}"] if rng.random() < 0.15 else []

            confidence = rng.choice([55, 62, 70, 74, 80, 85, 88, 92, 96])
            method = rng.choice(METHODS)
            dc_key = f"dc-{k_idx}-{r_idx}"
            domain_contacts.append({
                "key": dc_key,
                "search_result_key": sr_key,
                "domain": domain,
                "tags": rng.sample(tags_pool, k=min(len(tags_pool), rng.randint(1, 2))),
                "site_metadata": {
                    "title": company,
                    "description": "Демонстрационные данные для портфолио.",
                },
                "contacts_json": {
                    "emails": emails,
                    "telegram": tg,
                    "phones": phones,
                    "linkedin": linkedin,
                },
                "extraction_method": method,
                "confidence_score": confidence,
                "is_verified": confidence >= 85,
                "created_at": created + timedelta(minutes=position + 2),
                "updated_at": created + timedelta(minutes=position + 4),
            })

            stamp = created + timedelta(minutes=position + 3)
            for value in emails:
                contacts.append({"domain_contact_key": dc_key, "contact_type": "EMAIL",
                                 "value": value, "is_verified": confidence >= 85,
                                 "created_at": stamp})
            for value in tg:
                contacts.append({"domain_contact_key": dc_key, "contact_type": "TELEGRAM",
                                 "value": value, "is_verified": False, "created_at": stamp})
            for value in phones:
                contacts.append({"domain_contact_key": dc_key, "contact_type": "PHONE",
                                 "value": value, "is_verified": False, "created_at": stamp})
            for value in linkedin:
                contacts.append({"domain_contact_key": dc_key, "contact_type": "LINKEDIN",
                                 "value": value, "is_verified": False, "created_at": stamp})

            crawl_logs.append({
                "domain": domain,
                "url": f"https://{domain}/contacts",
                "status_code": rng.choice([200, 200, 200, 403, 404]),
                "error_message": None,
                "pages_crawled": rng.randint(1, 4),
                "duration_seconds": rng.randint(1, 12),
                "llm_model": "yandexgpt" if method == "llm" else None,
                "crawled_at": created + timedelta(minutes=position + 1),
            })

    runs = [
        {"run_id": f"{DEMO_MARKER}-run-1", "keyword_key": "kw-0", "status": "completed",
         "progress_percent": 100, "websites_processed": 37, "contacts_found": 48,
         "started_at": now - timedelta(days=1, hours=3), "error_message": None},
        {"run_id": f"{DEMO_MARKER}-run-2", "keyword_key": "kw-1", "status": "completed",
         "progress_percent": 100, "websites_processed": 24, "contacts_found": 31,
         "started_at": now - timedelta(days=2, hours=1), "error_message": None},
        {"run_id": f"{DEMO_MARKER}-run-3", "keyword_key": "kw-2", "status": "failed",
         "progress_percent": 40, "websites_processed": 9, "contacts_found": 11,
         "started_at": now - timedelta(hours=6),
         "error_message": "SERP provider timeout после 3 попыток"},
    ]

    queue = []
    statuses = ["completed"] * 7 + ["running", "pending", "pending", "retrying", "failed"]
    for i, status in enumerate(statuses):
        created = now - timedelta(minutes=rng.randint(2, 180))
        queue.append({
            "task_name": f"search_keyword: {KEYWORDS[i % len(KEYWORDS)][0]}",
            "task_type": "search_keyword" if i % 3 == 0 else rng.choice(
                ["crawl_domain", "extract_contacts", "save_results"]),
            "payload": '{"demo": true}',
            "status": status,
            "priority": rng.choice([0, 5, 10]),
            "retry_count": 1 if status == "retrying" else 0,
            "max_retries": 3,
            "error_message": "HTTP 429 от целевого сайта" if status == "failed" else None,
            "keyword_id": None,
            "created_at": created,
            "started_at": created + timedelta(seconds=5) if status != "pending" else None,
            "completed_at": created + timedelta(minutes=1) if status == "completed" else None,
        })

    return {
        "keywords": keywords,
        "search_results": search_results,
        "domain_contacts": domain_contacts,
        "contacts": contacts,
        "crawl_logs": crawl_logs,
        "pipeline_state": runs,
        "task_queue": queue,
    }


def summarize(data: dict) -> str:
    return (
        f"ключевых слов: {len(data['keywords'])}\n"
        f"результатов поиска: {len(data['search_results'])}\n"
        f"доменов с контактами: {len(data['domain_contacts'])}\n"
        f"контактов: {len(data['contacts'])}\n"
        f"записей обхода: {len(data['crawl_logs'])}\n"
        f"прогонов пайплайна: {len(data['pipeline_state'])}\n"
        f"задач в очереди: {len(data['task_queue'])}"
    )


def purge(session) -> None:
    from models.database import (
        Contact, CrawlLog, DomainContact, Keyword, PipelineState, SearchResult,
    )
    from models.task_queue import TaskQueue

    for model in (Contact, DomainContact, CrawlLog, SearchResult, TaskQueue,
                  PipelineState, Keyword):
        deleted = session.query(model).delete(synchronize_session=False)
        print(f"  удалено {model.__tablename__}: {deleted}")
    session.commit()


def insert_all(session, data: dict) -> None:
    from models.database import (
        Contact, ContactType, CrawlLog, DomainContact, Keyword, PipelineState,
        SearchResult,
    )
    from models.task_queue import TaskQueue

    kw_ids: dict[str, int] = {}
    for item in data["keywords"]:
        row = Keyword(
            keyword=item["keyword"], language=item["language"], country=item["country"],
            is_processed=item["is_processed"], last_crawled_at=item["last_crawled_at"],
            created_at=item["created_at"], updated_at=item["updated_at"],
        )
        session.add(row)
        session.flush()
        kw_ids[item["key"]] = row.id

    sr_ids: dict[str, int] = {}
    for item in data["search_results"]:
        row = SearchResult(
            keyword_id=kw_ids[item["keyword_key"]], url=item["url"], title=item["title"],
            snippet=item["snippet"], position=item["position"],
            is_processed=item["is_processed"], raw_search_query=item["raw_search_query"],
            created_at=item["created_at"],
        )
        session.add(row)
        session.flush()
        sr_ids[item["key"]] = row.id

    dc_ids: dict[str, int] = {}
    for item in data["domain_contacts"]:
        row = DomainContact(
            search_result_id=sr_ids[item["search_result_key"]], domain=item["domain"],
            tags=item["tags"], site_metadata=item["site_metadata"],
            contacts_json=item["contacts_json"], extraction_method=item["extraction_method"],
            confidence_score=item["confidence_score"], is_verified=item["is_verified"],
            created_at=item["created_at"], updated_at=item["updated_at"],
        )
        session.add(row)
        session.flush()
        dc_ids[item["key"]] = row.id

    for item in data["contacts"]:
        session.add(Contact(
            domain_contact_id=dc_ids[item["domain_contact_key"]],
            contact_type=ContactType[item["contact_type"]],
            value=item["value"], is_verified=item["is_verified"],
            created_at=item["created_at"],
        ))

    for item in data["crawl_logs"]:
        session.add(CrawlLog(**item))

    for item in data["pipeline_state"]:
        session.add(PipelineState(
            run_id=item["run_id"], keyword_id=kw_ids[item["keyword_key"]],
            status=item["status"], progress_percent=item["progress_percent"],
            websites_processed=item["websites_processed"],
            contacts_found=item["contacts_found"], started_at=item["started_at"],
            error_message=item["error_message"],
        ))

    for item in data["task_queue"]:
        session.add(TaskQueue(**item))

    session.commit()


def main() -> int:
    parser = argparse.ArgumentParser(description="Засев демо-данных B2B-кабинета")
    parser.add_argument("--dry-run", action="store_true", help="только показать план")
    parser.add_argument("--purge", action="store_true", help="очистить таблицы")
    parser.add_argument("--force", action="store_true", help="писать в непустую базу")
    parser.add_argument("--yes", action="store_true", help="без подтверждения")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--database-url",
        default=None,
        help="перебить DATABASE_URL из .env (например, для отдельной демо-базы)",
    )
    args = parser.parse_args()

    data = build_dataset(seed=args.seed)

    # Важно: выставляем переменную окружения ДО импорта config.settings,
    # иначе настройки прочитают .env и попадут в боевую базу.
    if args.database_url:
        import os
        os.environ["DATABASE_URL"] = args.database_url

    from config.settings import settings
    safe_url = settings.DATABASE_URL
    if "@" in safe_url and "://" in safe_url:
        head, tail = safe_url.split("://", 1)
        creds, host = tail.split("@", 1)
        user = creds.split(":")[0]
        safe_url = f"{head}://{user}:***@{host}"

    print(f"База: {safe_url}")
    print("\nБудет записано:")
    print(summarize(data))

    if args.dry_run:
        print("\n--dry-run: ничего не записано.")
        return 0

    if not args.yes:
        answer = input("\nПродолжить? [y/N] ").strip().lower()
        if answer not in ("y", "yes", "д"):
            print("Отменено.")
            return 1

    from models.database import Keyword, SessionLocal, init_db
    init_db()
    session = SessionLocal()
    try:
        if args.purge:
            print("\nОчистка:")
            purge(session)
            return 0

        existing = session.query(Keyword).count()
        if existing and not args.force:
            print(f"\nВ базе уже {existing} ключевых слов. Это похоже на боевую базу.")
            print("Остановлено. Для демо заведите отдельную БД.")
            print("Если уверены — повторите с --force.")
            return 2

        print("\nЗапись:")
        insert_all(session, data)
        print("  готово")
    except Exception as exc:  # noqa: BLE001
        session.rollback()
        print(f"\nОшибка: {type(exc).__name__}: {exc}")
        return 3
    finally:
        session.close()

    from models.database import Contact, DomainContact
    session = SessionLocal()
    try:
        print(
            f"\nИтог в базе: ключевых слов {session.query(Keyword).count()}, "
            f"доменов {session.query(DomainContact).count()}, "
            f"контактов {session.query(Contact).count()}"
        )
    finally:
        session.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
