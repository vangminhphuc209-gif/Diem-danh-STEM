import 'package:cloud_firestore/cloud_firestore.dart';
import '../../domain/entities/student.dart';

class StudentModel extends Student {
  const StudentModel({
    required super.id,
    required super.name,
    required super.studentCode,
    super.isPresent,
  });

  factory StudentModel.fromJson(Map<String, dynamic> json) {
    return StudentModel(
      id: json['id'] as String,
      name: json['name'] as String,
      studentCode: json['studentCode'] as String,
      isPresent: json['isPresent'] as bool? ?? false,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'name': name,
      'studentCode': studentCode,
      'isPresent': isPresent,
    };
  }

  factory StudentModel.fromFirestore(DocumentSnapshot doc) {
    final data = doc.data() as Map<String, dynamic>?;
    return StudentModel(
      id: doc.id,
      name: data?['name'] ?? '',
      studentCode: data?['studentCode'] ?? '',
      isPresent: data?['isPresent'] ?? false,
    );
  }
}
