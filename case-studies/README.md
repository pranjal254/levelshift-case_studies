# LevelShift — Success Stories & Case Studies

A structured Markdown archive of **262 customer success stories** published at [https://levelshift.com/success-stories](https://levelshift.com/success-stories).

> **Provenance & use.** Scraped from public, crawl-permitted pages on `levelshift.com` on **2026-07-27**. Content © LevelShift. This is an internal archival/reference copy for sales and review purposes — verify against the live source before external use.

## At a glance

| Metric | Value |
| --- | --- |
| Case studies | 262 |
| Categories | 29 |
| Industries | 10 |
| Technologies | 17 |

## Browse

- **[Full alphabetical index →](INDEX.md)**
- **[By industry →](indexes/by-industry.md)**
- **[By technology →](indexes/by-technology.md)**
- **[By service & solution →](indexes/by-service.md)**

## By category

Each category is a folder; open its `README.md` for the list, or a slug file for the full story.

| Category | Count |
| --- | --- |
| [Sales Cloud](sales-cloud/) | 51 |
| [ERP Modernization](erp-modernization/) | 31 |
| [CRM Solutions](crm-solutions/) | 30 |
| [Enterprise Integration](enterprise-integration/) | 29 |
| [Service Cloud](service-cloud/) | 15 |
| [Revenue Cloud](revenue-cloud/) | 14 |
| [Low Code Solutions](low-code-solutions/) | 11 |
| [Business Intelligence](business-intelligence/) | 9 |
| [Enterprise AI](enterprise-ai/) | 9 |
| [Marketing Cloud](marketing-cloud/) | 8 |
| [Medical Records Review](medical-records-review/) | 7 |
| [Test Data Management](test-data-management/) | 6 |
| [Data Analytics](data-analytics/) | 5 |
| [Data Management Services](data-management-services/) | 5 |
| [Lease Management](lease-management/) | 5 |
| [Microsoft Fabric](microsoft-fabric/) | 4 |
| [Data Engineering](data-engineering/) | 3 |
| [Manufacturing](manufacturing/) | 3 |
| [Compliance](compliance/) | 2 |
| [Data Governance](data-governance/) | 2 |
| [Healthcare](healthcare/) | 2 |
| [Microsoft Azure](microsoft-azure/) | 2 |
| [Revenue Cycle Management](revenue-cycle-management/) | 2 |
| [Salesforce](salesforce/) | 2 |
| [Cloud Adoption](cloud-adoption/) | 1 |
| [Finance and Operations](finance-and-operations/) | 1 |
| [Financial Services](financial-services/) | 1 |
| [Non-profit](non-profit/) | 1 |
| [Uncategorized](uncategorized/) | 1 |

## How this was built

- `scrape.py` — enumerates detail pages from `sitemap.xml`, fetches concurrently (HTTP/2, polite, cached to `_cache/`), parses each into `_data/all.json`.
- `build_md.py` — renders this tree from `_data/all.json` (re-runnable offline).
- Stack: Python 3.11 · httpx · BeautifulSoup (lxml) · markdownify.
