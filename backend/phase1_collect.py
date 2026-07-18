import sqlite3
import datetime
import os
from google_play_scraper import reviews, Sort

DB_PATH = "discovery.db"
REPORT_PATH = "01_collection_report.md"

APPS = {
    "Blinkit": "com.grofers.customerapp",
    "Zepto": "com.zeptoconsumerapp"
}

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS raw_feedback (
        id TEXT PRIMARY KEY,
        source TEXT,
        product TEXT,
        content TEXT,
        rating INTEGER,
        date TEXT,
        upvotes INTEGER
    )''')
    conn.commit()
    return conn

def scrape_reviews(app_name, package_name, count=1000):
    print(f"Scraping {count} latest reviews for {app_name}...")
    try:
        result, continuation_token = reviews(
            package_name,
            lang='en',
            country='in',
            sort=Sort.NEWEST,
            count=count
        )
        return result
    except Exception as e:
        print(f"Error scraping {app_name}: {e}")
        return []

def main():
    print("Initializing Database...")
    conn = init_db()
    c = conn.cursor()
    
    stats = {}
    total_inserted = 0
    total_duplicates = 0

    for app_name, pkg in APPS.items():
        revs = scrape_reviews(app_name, pkg, 1000)
        inserted = 0
        duplicates = 0
        for r in revs:
            try:
                c.execute('''INSERT INTO raw_feedback 
                             (id, source, product, content, rating, date, upvotes)
                             VALUES (?, ?, ?, ?, ?, ?, ?)''',
                          (r['reviewId'], 'playstore', app_name, r['content'], 
                           r['score'], r['at'].strftime("%Y-%m-%d %H:%M:%S"), r['thumbsUpCount']))
                inserted += 1
            except sqlite3.IntegrityError:
                duplicates += 1
        
        conn.commit()
        stats[app_name] = {"inserted": inserted, "duplicates": duplicates}
        total_inserted += inserted
        total_duplicates += duplicates

    print("Generating Validation Report...")
    report = f"""## 📊 Collection Report — Phase 1
─────────────────────────────────────────
**Date:** {datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
**Sources Scraped:** Google Play Store

### Data Breakdown:
"""
    for app, s in stats.items():
        report += f"- **{app}**: {s['inserted']} new reviews collected (Skipped {s['duplicates']} duplicates)\n"

    report += f"""
### Summary:
- **Total Corpus:** {total_inserted} documents
- **Total Duplicates Skipped:** {total_duplicates}
- **Database:** `discovery.db` (SQLite)
- **Status:** Ready for Chunking & Embedding (Phase 2)
"""
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write(report)
    
    print("Phase 1 Complete! Database and report generated successfully.")

if __name__ == "__main__":
    main()
