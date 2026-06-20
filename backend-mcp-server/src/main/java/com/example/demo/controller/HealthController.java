package com.example.demo.controller;

import com.example.demo.entity.UserProfile;
import com.example.demo.repository.UserProfileRepository;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.Optional;

@RestController
@RequestMapping("/api/mcp/health")
public class HealthController {

    @Autowired
    private UserProfileRepository userProfileRepository;

    // Skill 1: AI gọi API này để lấy hồ sơ bệnh nhân trước khi tư vấn
    @GetMapping("/profile/{id}")
    public ResponseEntity<UserProfile> getUserProfile(@PathVariable Integer id) {
        Optional<UserProfile> profile = userProfileRepository.findById(id);
        return profile.map(ResponseEntity::ok).orElseGet(() -> ResponseEntity.notFound().build());
    }

    // Skill 2: Giả lập việc tìm kiếm hướng dẫn y tế (Medical Guidelines)
    @GetMapping("/guidelines")
    public ResponseEntity<String> getMedicalGuidelines(@RequestParam String symptom) {
        // Trong thực tế, hàm này sẽ query một CSDL y khoa
        String mockGuideline = "Nếu bị " + symptom
                + " kèm theo sốt cao trên 39 độ, vui lòng đến cơ sở y tế gần nhất. Nếu triệu chứng nhẹ, hãy kiên nhẫn nghỉ ngơi và uống nhiều nước.";
        return ResponseEntity.ok(mockGuideline);
    }
}
