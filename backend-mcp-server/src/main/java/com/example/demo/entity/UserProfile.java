package com.example.demo.entity;
// Lưu ý: Nếu IDE báo lỗi gạch đỏ ở dòng package này, 

// bạn hãy sửa lại cho khớp với tên đường dẫn thư mục thực tế của bạn nhé.

import jakarta.persistence.*;
import lombok.Data;

@Entity
@Table(name = "userprofiles")
@Data
public class UserProfile {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "userid")
    private Integer userId;

    @Column(name = "fullname")
    private String fullName;

    @Column(name = "age")
    private Integer age;

    @Column(name = "gender")
    private String gender;

    @Column(name = "weightkg")
    private Double weightKg;

    @Column(name = "allergies")
    private String allergies;

    @Column(name = "medicalhistory")
    private String medicalHistory;
}