import 'package:equatable/equatable.dart';

class AttendanceSession extends Equatable {
  final String sessionId;
  final DateTime date;
  final String classId;

  const AttendanceSession({
    required this.sessionId,
    required this.date,
    required this.classId,
  });

  @override
  List<Object?> get props => [sessionId, date, classId];
}
