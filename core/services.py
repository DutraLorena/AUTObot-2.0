from core.db import exec_sql, fetch_all, fetch_one

def log_public_query(vehicle_type, brand, model, year, fipe_code, result_value, reference_month):
    exec_sql("""
      INSERT INTO public_query_logs(vehicle_type, brand, model, year, fipe_code, result_value, reference_month)
      VALUES(?,?,?,?,?,?,?)
    """, (vehicle_type, brand, model, year, fipe_code, result_value, reference_month))

def approve_store(store_id: int, reviewer_id: int, notes: str = ""):
    exec_sql("""
      UPDATE stores
      SET status='APPROVED', reviewed_by_user_id=?, reviewed_at=datetime('now'), review_notes=?
      WHERE id=?
    """, (reviewer_id, notes, store_id))

def reject_store(store_id: int, reviewer_id: int, notes: str):
    exec_sql("""
      UPDATE stores
      SET status='REJECTED', reviewed_by_user_id=?, reviewed_at=datetime('now'), review_notes=?
      WHERE id=?
    """, (reviewer_id, notes, store_id))

def approve_survey(survey_id: int, reviewer_id: int, notes: str = ""):
    exec_sql("""
      UPDATE surveys
      SET status='APPROVED', reviewed_by_user_id=?, reviewed_at=datetime('now'), review_notes=?
      WHERE id=?
    """, (reviewer_id, notes, survey_id))

def reject_survey(survey_id: int, reviewer_id: int, notes: str):
    exec_sql("""
      UPDATE surveys
      SET status='REJECTED', reviewed_by_user_id=?, reviewed_at=datetime('now'), review_notes=?
      WHERE id=?
    """, (reviewer_id, notes, survey_id))

def run_monthly_average_batch(year_month: str):
    """
    year_month: 'YYYY-MM'
    calcula médias de itens de surveys aprovadas daquele mês
    """
    rows = fetch_all("""
      SELECT si.brand, si.model, AVG(si.price) AS avg_price, COUNT(*) AS n
      FROM survey_items si
      JOIN surveys s ON s.id = si.survey_id
      WHERE s.status='APPROVED'
        AND substr(s.survey_date, 1, 7) = ?
      GROUP BY si.brand, si.model
    """, (year_month,))

    # upsert simples
    for r in rows:
        exec_sql("""
          INSERT INTO monthly_averages(year_month, brand, model, avg_price, sample_count)
          VALUES(?,?,?,?,?)
          ON CONFLICT(year_month, brand, model)
          DO UPDATE SET avg_price=excluded.avg_price, sample_count=excluded.sample_count, created_at=datetime('now')
        """, (year_month, r["brand"], r["model"], float(r["avg_price"]), int(r["n"])))

    return len(rows)
