package com.nnson128.transfer.entity;

import jakarta.persistence.*;
import com.fasterxml.jackson.annotation.JsonIgnore;
import lombok.Data;
import lombok.NoArgsConstructor;
import lombok.experimental.SuperBuilder;
import org.hibernate.annotations.CreationTimestamp;
import org.hibernate.annotations.UpdateTimestamp;
import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.UUID;

@Entity
@Table(name = "transactions", uniqueConstraints = @UniqueConstraint(
        name = "uk_transfer_sender_intent", columnNames = {"from_account_number", "idempotency_key"}))
@Data
@SuperBuilder
@NoArgsConstructor
public class Transaction {
    @Id
    private String id; // UUID

    @Column(name = "from_account_number")
    private String fromAccountNumber;
    @JsonIgnore
    @Column(name = "idempotency_key", length = 36)
    private String idempotencyKey;
    private String toAccountNumber;
    @Column(precision = 15, scale = 2)
    private BigDecimal amount;
    private String description;
    private String status; // PENDING, PROCESSING, SUCCESS, FAILED, COMPENSATED
    private String failureReason;
    private int retryCount = 0;
    
    @CreationTimestamp
    private LocalDateTime createdAt;
    
    @UpdateTimestamp
    private LocalDateTime updatedAt;

    @PrePersist
    public void ensureId(){
        if(this.id == null){
            this.id = UUID.randomUUID().toString();
        }
    }
}
