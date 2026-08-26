import '../../domain/entities/attendance_session.dart';

class AttendanceSessionModel extends AttendanceSession {
  const AttendanceSessionModel({
    required super.sessionId,
    required super.date,
    required super.classId,
  });

  factory AttendanceSessionModel.fromJson(Map<String, dynamic> json) {
    return AttendanceSessionModel(
      sessionId: json['sessionId'] as String,
      date: DateTime.parse(json['date'] as String),
      classId: json['classId'] as String,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'sessionId': sessionId,
      'date': date.toIso8601String(),
      'classId': classId,
    };
  }
  
  factory AttendanceSessionModel.fromEntity(AttendanceSession session) {
    return AttendanceSessionModel(
      sessionId: session.sessionId,
      date: session.date,
      classId: session.classId,
    );
  }
}
