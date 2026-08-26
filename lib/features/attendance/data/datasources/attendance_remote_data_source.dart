import 'package:cloud_firestore/cloud_firestore.dart';
import '../models/student_model.dart';
import '../models/attendance_session_model.dart';
import '../../domain/entities/attendance_session.dart';

abstract class AttendanceRemoteDataSource {
  Future<List<StudentModel>> getStudentsByClass(String classId);
  Future<void> saveAttendanceStatus(AttendanceSession session, List<StudentModel> students);
}

class AttendanceRemoteDataSourceImpl implements AttendanceRemoteDataSource {
  final FirebaseFirestore firestore;

  AttendanceRemoteDataSourceImpl({required this.firestore});

  @override
  Future<List<StudentModel>> getStudentsByClass(String classId) async {
    final snapshot = await firestore
        .collection('classes')
        .doc(classId)
        .collection('students')
        .get();

    return snapshot.docs.map((doc) => StudentModel.fromFirestore(doc)).toList();
  }

  @override
  Future<void> saveAttendanceStatus(AttendanceSession session, List<StudentModel> students) async {
    final batch = firestore.batch();
    
    final sessionRef = firestore.collection('attendance_sessions').doc(session.sessionId);
    batch.set(sessionRef, AttendanceSessionModel.fromEntity(session).toJson());

    for (var student in students) {
      final recordRef = sessionRef.collection('records').doc(student.id);
      batch.set(recordRef, {
        'studentId': student.id,
        'isPresent': student.isPresent,
      });
    }

    await batch.commit();
  }
}
