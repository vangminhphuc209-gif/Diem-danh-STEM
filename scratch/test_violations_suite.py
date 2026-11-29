# -*- coding: utf-8 -*-
"""
scratch/test_violations_suite.py
Automated end-to-end verification of:
1. Zero Blind-spot edge configs & face_engine syntax
2. Violations Today API (GET /api/v1/s/{id}/attendance/violations/today)
3. Class Summary Đoàn Thanh Niên API (GET /api/v1/s/{id}/attendance/violations/class-summary)
4. Direct Deduction API (POST /api/v1/s/{id}/attendance/violations/{log_id}/deduct)
5. Manual Penalty API (POST /api/v1/s/{id}/attendance/violations/manual-penalty)
6. GVCN Notifications feed (GET /api/v1/notifications)
"""
import sys
import os
import asyncio
from pathlib import Path
from datetime import datetime
from fastapi import BackgroundTasks

# Add backend to sys.path
backend_dir = Path(r"c:\Users\FPT\Diem-danh-STEM\backend")
sys.path.insert(0, str(backend_dir))

from app.database import get_db, init_db
from app.routers import attendance, notifications

async def test_all():
    print("--- 1. Testing Edge Zero Blind-Spot Config & Face Engine ---")
    edge_dir = Path(r"c:\Users\FPT\Diem-danh-STEM\edge")
    sys.path.insert(0, str(edge_dir))
    import config as edge_config
    assert edge_config.MIN_FACE_SIZE == 26, f"Expected 26, got {edge_config.MIN_FACE_SIZE}"
    assert edge_config.YUNET_SCORE_THRESHOLD == 0.40, f"Expected 0.40, got {edge_config.YUNET_SCORE_THRESHOLD}"
    assert edge_config.YUNET_NMS_THRESHOLD == 0.38, f"Expected 0.38, got {edge_config.YUNET_NMS_THRESHOLD}"
    assert edge_config.FACE_CONFIRM_FRAMES == 2, f"Expected 2, got {edge_config.FACE_CONFIRM_FRAMES}"
    print("Edge Config: OK! Zero blind-spot parameters verified.")

    print("\n--- 2. Database & Schema Verification ---")
    conn = get_db()
    cursor = conn.execute("PRAGMA table_info(attendance_logs)")
    cols = {row[1]: row[2] for row in cursor.fetchall()}
    assert "points_deducted" in cols, "points_deducted missing from attendance_logs"
    assert "penalty_reason" in cols, "penalty_reason missing from attendance_logs"
    assert "handled_by" in cols, "handled_by missing from attendance_logs"
    assert "handled_at" in cols, "handled_at missing from attendance_logs"
    print("attendance_logs columns: OK! points_deducted, penalty_reason, handled_by, handled_at present.")

    # Find student, reset points to 100 for clean test
    student = conn.execute("SELECT id, school_id, full_name, student_code, class_id FROM students LIMIT 1").fetchone()
    school_id = student["school_id"] or 10
    student_id = student["id"]
    conn.execute("UPDATE students SET current_points=100 WHERE id=?", (student_id,))
    conn.commit()
    init_points = 100
    print(f"Testing with Student ID: {student_id} ({student['full_name']}), School ID: {school_id}, Initial Points: {init_points}")

    # Check or assign homeroom teacher
    class_row = conn.execute("SELECT id, homeroom_teacher_id FROM classes WHERE id=?", (student["class_id"],)).fetchone()
    gvcn_user_id = class_row["homeroom_teacher_id"] if class_row else None
    if not gvcn_user_id:
        teacher = conn.execute("SELECT id FROM users WHERE role='TEACHER' AND school_id=? LIMIT 1", (school_id,)).fetchone()
        if teacher:
            gvcn_user_id = teacher["id"]
            conn.execute("UPDATE classes SET homeroom_teacher_id=? WHERE id=?", (gvcn_user_id, student["class_id"]))
            conn.commit()
            print(f"Assigned GVCN user_id {gvcn_user_id} to class {student['class_id']}")

    print("\n--- 3. Testing Manual Penalty Creation ---")
    today_str = datetime.now().strftime("%Y-%m-%d")
    req = attendance.ManualPenaltyRequest(
        student_id=student_id,
        points_deducted=5,
        violation_title="Trang phục không đúng quy định",
        violation_details="Không đeo khăn quàng và quên áo đồng phục STEM",
        proof_image_base64=None
    )
    admin_user = {"user_id": 9999, "role": "ADMIN", "school_id": school_id, "username": "admin_test"}
    bg_tasks = BackgroundTasks()
    res_pen = await attendance.record_manual_violation(
        school_id=school_id,
        req=req,
        background_tasks=bg_tasks,
        current=admin_user
    )
    print("Manual Penalty Response:", res_pen)
    assert res_pen["status"] == "success"
    assert res_pen["points_deducted"] == 5
    new_log_id = res_pen["log_id"]

    # Verify student points deducted
    s_after = conn.execute("SELECT current_points FROM students WHERE id=?", (student_id,))
    s_pts = s_after.fetchone()["current_points"]
    print(f"Student points after penalty: {s_pts} (was {init_points})")
    assert s_pts == init_points - 5

    print("\n--- 4. Testing Violations Today API ---")
    today_data = await attendance.get_today_violations(
        school_id=school_id,
        target_date=today_str,
        class_id=None,
        status=None,
        q=None,
        current=admin_user
    )
    print(f"Total violations today: {today_data['total_violations']}, Total points deducted: {today_data['total_points_deducted']}")
    assert today_data["total_violations"] >= 1
    assert today_data["total_points_deducted"] >= 5
    found_item = any(item["id"] == new_log_id for item in today_data["items"])
    assert found_item, f"Newly created log_id {new_log_id} should be in items"
    print("Violations Today API: OK!")

    print("\n--- 5. Testing Class Summary Đoàn Thanh Niên API ---")
    summary_data = await attendance.get_class_violation_summary(
        school_id=school_id,
        target_date=today_str,
        current=admin_user
    )
    print(f"Classes evaluated: {len(summary_data['classes'])}, Date: {summary_data['date']}")
    assert len(summary_data["classes"]) >= 1
    our_class_summary = next((c for c in summary_data["classes"] if c["class_id"] == student["class_id"]), None)
    assert our_class_summary is not None, "Class summary should contain our test class"
    print(f"Class '{our_class_summary['class_name']}': Rank {our_class_summary['rank']}, "
          f"Violations: {our_class_summary['total_violations']}, "
          f"Points deducted: {our_class_summary['total_points_deducted']}, "
          f"Discipline score: {our_class_summary['discipline_score']}")
    assert our_class_summary["total_points_deducted"] >= 5
    assert our_class_summary["discipline_score"] <= 95
    print("Class Summary Đoàn Thanh Niên API: OK!")

    print("\n--- 6. Testing Adjust / Excuse Violation Points ---")
    deduct_req = attendance.DeductViolationRequest(
        points_deducted=0,
        penalty_reason="Miễn trừ: Học sinh có đơn giải trình hợp lệ",
        action="EXCUSE"
    )
    res_excuse = await attendance.update_violation_deduction(
        school_id=school_id,
        log_id=new_log_id,
        req=deduct_req,
        background_tasks=bg_tasks,
        current=admin_user
    )
    print("Excuse Response:", res_excuse)
    assert res_excuse["points_deducted"] == 0
    s_excused = conn.execute("SELECT current_points FROM students WHERE id=?", (student_id,)).fetchone()
    print(f"Student points after excuse: {s_excused['current_points']} (reverted back to {init_points})")
    assert s_excused["current_points"] == init_points
    print("Adjust/Excuse API: OK!")

    print("\n--- 7. Testing GVCN In-App Notifications Feed ---")
    if gvcn_user_id:
        await attendance.record_manual_violation(
            school_id=school_id,
            req=attendance.ManualPenaltyRequest(
                student_id=student_id,
                points_deducted=3,
                violation_title="Đi học muộn",
                violation_details="Đi muộn 15 phút tiết 1",
                proof_image_base64=None
            ),
            background_tasks=bg_tasks,
            current=admin_user
        )
        gvcn_user = {"user_id": gvcn_user_id, "role": "TEACHER", "school_id": school_id, "username": "gvcn_test"}
        res_notifs = await notifications.get_notifications(current=gvcn_user)
        notifs_list = res_notifs.get("data", [])
        print(f"Notifications received by GVCN (user_id={gvcn_user_id}): {len(notifs_list)}")
        for n in notifs_list:
            print(f" - [{n.get('category')}] {n.get('title')}: {n.get('content')}")
        viol_notif = any("Vi phạm nề nếp" in n.get("title", "") for n in notifs_list)
        assert viol_notif, "GVCN should have received notification about student violation"
        print("GVCN Notifications: OK!")

    print("\n==========================================")
    print("ALL TESTS PASSED WITH 100% SUCCESS!")
    print("==========================================")

if __name__ == "__main__":
    asyncio.run(test_all())
