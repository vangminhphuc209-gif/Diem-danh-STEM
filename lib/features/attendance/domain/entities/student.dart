import 'package:equatable/equatable.dart';

class Student extends Equatable {
  final String id;
  final String name;
  final String studentCode;
  final bool isPresent;

  const Student({
    required this.id,
    required this.name,
    required this.studentCode,
    this.isPresent = false,
  });

  @override
  List<Object?> get props => [id, name, studentCode, isPresent];

  Student copyWith({
    String? id,
    String? name,
    String? studentCode,
    bool? isPresent,
  }) {
    return Student(
      id: id ?? this.id,
      name: name ?? this.name,
      studentCode: studentCode ?? this.studentCode,
      isPresent: isPresent ?? this.isPresent,
    );
  }
}
