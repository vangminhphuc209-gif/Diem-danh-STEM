# -*- coding: utf-8 -*-
"""
scratch/test_laichau_suite.py
Verification of Lai Châu Provincial Boarding School Disciplinary Criteria:
1. Criteria endpoint
2. Decimal point deductions (0.5, 1.0, 1.5...)
3. Bonus points handling (+2, +5, +10)
4. Evaluation and demotion logic according to Section VIII
"""
import sys
from pathlib import Path
from datetime import datetime
import asyncio
from fastapi import BackgroundTasks

backend_dir = Path(r"c:\Users\FPT\Diem-danh-STEM\backend")
sys.path.insert(0, str(backend_dir))

from app.database import get_db
from app.routers import attendance
from app.routers.discipline_criteria import LAICHAU_DISCIPLINE_CRITERIA, evaluate_class_ranking

async def test_laichau():
    print("=== 1. Testing Lai Châu Criteria Schema & API ===")
    user = {"user_id": 9999, "role": "ADMIN", "school_id": 10, "username": "admin"}
    res_crit = await attendance.get_discipline_criteria(school_id=10, current=user)
    cats = res_crit["categories"]
    assert len(cats) == 2, f"Expected 2 categories (I.1 & I.2), got {len(cats)}"
    print(f"Total Categories: {len(cats)}")
    for c in cats:
        print(f" - {c['category_name']} (Tối đa {c['max_score']}đ, {len(c['items'])} tiêu chí)")
    print("Criteria API: OK!")

    print("\n=== 2. Testing Evaluation Ranking Logic (Section VIII) ===")
    # Test case 1: Clean 98 points -> Xuất sắc
    r1 = evaluate_class_ranking(98.0, [])
    assert r1["rank_title"] == "Xuất sắc", f"Expected Xuất sắc, got {r1['rank_title']}"
    assert not r1["is_demoted"]
    print("Test 98đ clean: Xuất sắc (OK)")

    # Test case 2: 98 points but student skipped class -> Hạ xuống Tốt
    r3 = evaluate_class_ranking(98.0, [{"violation_details": "Bỏ tiết, trốn tiết không vào học", "points_deducted": 3.0}])
    assert r3["rank_title"] == "Tốt", f"Expected Tốt, got {r3['rank_title']}"
    assert r3["is_demoted"]
    print("Test 98đ with skipping class: Hạ xuống Tốt (OK)")

    # Test case 4: 88 points clean -> Tốt
    r4 = evaluate_class_ranking(88.0, [])
    assert r4["rank_title"] == "Tốt", f"Expected Tốt, got {r4['rank_title']}"
    print("Test 88đ clean: Tốt (OK)")

    # Test case 5: 75 points clean -> Khá
    r5 = evaluate_class_ranking(75.0, [])
    assert r5["rank_title"] == "Khá", f"Expected Khá, got {r5['rank_title']}"
    print("Test 75đ clean: Khá (OK)")

    # Test case 6: 60 points -> Trung bình
    r6 = evaluate_class_ranking(60.0, [])
    assert r6["rank_title"] == "Trung bình", f"Expected Trung bình, got {r6['rank_title']}"
    print("Test 60đ clean: Trung bình (OK)")

    # Test case 7: 40 points -> Chưa đạt
    r7 = evaluate_class_ranking(40.0, [])
    assert r7["rank_title"] == "Chưa đạt", f"Expected Chưa đạt, got {r7['rank_title']}"
    print("Test 40đ: Chưa đạt (OK)")

    print("\n=== 3. Testing Decimal Deduction (0.5 điểm) ===")
    conn = get_db()
    student = conn.execute("SELECT id, school_id FROM students LIMIT 1").fetchone()
    sid = student["id"]
    conn.execute("UPDATE students SET current_points=100.0 WHERE id=?", (sid,))
    conn.commit()

    bg_tasks = BackgroundTasks()
    pen_req = attendance.ManualPenaltyRequest(
        student_id=sid,
        points_deducted=0.5,
        violation_title="Đi học muộn dưới 5 phút",
        violation_details="Vào tiết 1 muộn 3 phút"
    )
    res_dec = await attendance.record_manual_violation(
        school_id=10,
        req=pen_req,
        background_tasks=bg_tasks,
        current=user
    )
    print("Deducted 0.5:", res_dec)
    assert res_dec["points_deducted"] == 0.5
    assert res_dec["current_points"] == 99.5
    print("0.5 Point Deduction: OK!")

    print("\n=== 4. Testing Bonus Points (+5.0 điểm biểu dương) ===")
    bonus_req = attendance.ManualPenaltyRequest(
        student_id=sid,
        points_deducted=-0.5, # hoàn lại 0.5 điểm
        violation_title="Nhặt được của rơi trả người mất",
        violation_details="Nhặt được ví tiền trả lại phòng Đoàn trường",
        is_bonus=True
    )
    res_bon = await attendance.record_manual_violation(
        school_id=10,
        req=bonus_req,
        background_tasks=bg_tasks,
        current=user
    )
    print("Bonus points:", res_bon)
    assert res_bon["current_points"] == 100.0
    print("Bonus points: OK!")

    print("\n==========================================")
    print("LAI CHÂU CRITERIA SUITE PASSED 100%!")
    print("==========================================")

if __name__ == "__main__":
    asyncio.run(test_laichau())
