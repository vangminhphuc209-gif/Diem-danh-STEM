import 'dart:convert';
import 'package:hive/hive.dart';
import '../models/student_model.dart';
import '../models/attendance_session_model.dart';
import '../../domain/entities/attendance_session.dart';

abstract class AttendanceLocalDataSource {
  Future<void> cacheStudents(String classId, List<StudentModel> students);
  Future<List<StudentModel>> getCachedStudents(String classId);
  
  Future<void> cacheAttendanceStatus(AttendanceSession session, List<StudentModel> students);
  Future<List<Map<String, dynamic>>> getUnsyncedAttendance();
  Future<void> clearUnsyncedAttendance();
}

const cachedStudentsKey = 'CACHED_STUDENTS';
const unsyncedAttendanceKey = 'UNSYNCED_ATTENDANCE';

class AttendanceLocalDataSourceImpl implements AttendanceLocalDataSource {
  final Box cacheBox;

  AttendanceLocalDataSourceImpl({required this.cacheBox});

  @override
  Future<void> cacheStudents(String classId, List<StudentModel> students) {
    final jsonList = students.map((s) => s.toJson()).toList();
    return cacheBox.put('${cachedStudentsKey}_$classId', jsonEncode(jsonList));
  }

  @override
  Future<List<StudentModel>> getCachedStudents(String classId) {
    final jsonString = cacheBox.get('${cachedStudentsKey}_$classId');
    if (jsonString != null) {
      final List decodedJson = jsonDecode(jsonString);
      return Future.value(
        decodedJson.map((json) => StudentModel.fromJson(json)).toList(),
      );
    } else {
      throw Exception('Cache Not Found');
    }
  }

  @override
  Future<void> cacheAttendanceStatus(AttendanceSession session, List<StudentModel> students) async {
    final unsyncedListStr = cacheBox.get(unsyncedAttendanceKey);
    List<dynamic> unsyncedList = [];
    if (unsyncedListStr != null) {
      unsyncedList = jsonDecode(unsyncedListStr);
    }

    final dataToSync = {
      'session': AttendanceSessionModel.fromEntity(session).toJson(),
      'students': students.map((s) => s.toJson()).toList(),
    };

    unsyncedList.add(dataToSync);
    await cacheBox.put(unsyncedAttendanceKey, jsonEncode(unsyncedList));
  }

  @override
  Future<List<Map<String, dynamic>>> getUnsyncedAttendance() {
    final unsyncedListStr = cacheBox.get(unsyncedAttendanceKey);
    if (unsyncedListStr != null) {
      final List<dynamic> decodedList = jsonDecode(unsyncedListStr);
      return Future.value(List<Map<String, dynamic>>.from(decodedList));
    }
    return Future.value([]);
  }

  @override
  Future<void> clearUnsyncedAttendance() {
    return cacheBox.delete(unsyncedAttendanceKey);
  }
}
