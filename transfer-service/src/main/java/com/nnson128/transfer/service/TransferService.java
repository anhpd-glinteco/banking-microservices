package com.nnson128.transfer.service;

import com.nnson128.common.dto.TransferRequestDTO;
import com.nnson128.common.event.TransactionCreatedEvent;
import com.nnson128.common.event.TransferCompletedEvent;
import com.nnson128.common.event.TransferFailedEvent;
import com.nnson128.transfer.entity.Transaction;
import com.nnson128.transfer.client.AccountClient;
import com.nnson128.transfer.kafka.TransferKafkaProducer;
import com.nnson128.transfer.repository.TransactionRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.dao.DataIntegrityViolationException;
import com.nnson128.common.exception.DuplicateResourceException;

import java.util.Objects;
import java.util.regex.Pattern;
import org.springframework.transaction.annotation.Transactional;

@Service
@RequiredArgsConstructor
@Slf4j
public class TransferService {
    private static final Pattern INTENT_KEY = Pattern.compile("[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}");
    private final TransactionRepository transactionRepository;
    private final TransferKafkaProducer kafkaProducer;
    private final AccountClient accountClient;

    public Transaction initiateTransfer(TransferRequestDTO request) {
        return initiateTransfer(request, null);
    }

    public Transaction initiateTransfer(TransferRequestDTO request, String intentKey) {
        if (request == null || request.getFromAccountNumber() == null || request.getFromAccountNumber().isBlank()
                || request.getFromAccountNumber().length() > 255
                || request.getToAccountNumber() == null || request.getToAccountNumber().isBlank()
                || request.getToAccountNumber().length() > 255
                || request.getFromAccountNumber().equals(request.getToAccountNumber())
                || request.getAmount() == null || request.getAmount().signum() <= 0
                || request.getAmount().scale() > 2 || request.getAmount().precision() - request.getAmount().scale() > 13
                || (request.getDescription() != null && request.getDescription().length() > 255)) {
            throw new IllegalArgumentException("Transfer fields are invalid");
        }
        if (intentKey != null && !INTENT_KEY.matcher(intentKey).matches()) {
            throw new IllegalArgumentException("Idempotency-Key must be a lowercase UUID");
        }
        accountClient.requireSender(request.getFromAccountNumber());
        if (intentKey != null) return initiateKeyedTransfer(request, intentKey);

        // Compatibility for old clients omitting the explicit intent key.
        Transaction existingTx = transactionRepository.findPendingOrProcessingTransaction(
            request.getFromAccountNumber(), 
            request.getToAccountNumber(), 
            request.getAmount()
        );
        
        if (existingTx != null) {
            log.warn("Duplicate transfer request detected, returning existing transaction: {}", existingTx.getId());
            return existingTx;
        }

        accountClient.requireAccount(request.getToAccountNumber());

        Transaction tx = Transaction.builder()
                .fromAccountNumber(request.getFromAccountNumber())
                .toAccountNumber(request.getToAccountNumber())
                .amount(request.getAmount())
                .description(request.getDescription())
                .status("PENDING")
                .retryCount(0)
                .build();
        transactionRepository.save(tx);

        publishTransfer(request, tx);

        tx.setStatus("PROCESSING");
        transactionRepository.save(tx);
        return tx;
    }

    private Transaction initiateKeyedTransfer(TransferRequestDTO request, String key) {
        String sender = request.getFromAccountNumber();
        var existing = transactionRepository.findByFromAccountNumberAndIdempotencyKey(sender, key);
        if (existing.isPresent()) return sameIntent(existing.get(), request);

        accountClient.requireAccount(request.getToAccountNumber());
        Transaction candidate = Transaction.builder()
                .fromAccountNumber(sender).toAccountNumber(request.getToAccountNumber())
                .idempotencyKey(key).amount(request.getAmount()).description(request.getDescription())
                .status("PROCESSING").retryCount(0).build();
        Transaction persisted;
        try {
            // This repository operation commits the unique intent before any event is published.
            persisted = transactionRepository.saveAndFlush(candidate);
        } catch (DataIntegrityViolationException conflict) {
            // A concurrent winner may have committed the same sender/key while we performed preflight.
            return sameIntent(transactionRepository.findByFromAccountNumberAndIdempotencyKey(sender, key)
                    .orElseThrow(() -> conflict), request);
        }
        publishTransfer(request, persisted);
        return persisted;
    }

    private Transaction sameIntent(Transaction existing, TransferRequestDTO request) {
        if (!Objects.equals(existing.getToAccountNumber(), request.getToAccountNumber())
                || existing.getAmount().compareTo(request.getAmount()) != 0
                || !Objects.equals(existing.getDescription(), request.getDescription())) {
            throw new DuplicateResourceException("Idempotency-Key already used for a different transfer");
        }
        return existing;
    }

    private void publishTransfer(TransferRequestDTO request, Transaction tx) {
        TransactionCreatedEvent event = TransactionCreatedEvent.builder()
                .transactionId(tx.getId())
                .fromAccountId(request.getFromAccountNumber())
                .toAccountId(request.getToAccountNumber())
                .amount(request.getAmount())
                .description(request.getDescription())
                .eventType("TRANSACTION_CREATED")
                .build();
        
        kafkaProducer.sendEvent("banking.transaction", event);
    }

    @Transactional
    public void handleTransferCompleted(TransferCompletedEvent event) {
        transactionRepository.findById(event.getTransactionId()).ifPresent(tx -> {
            tx.setStatus("SUCCESS");
            transactionRepository.save(tx);
            log.info("Transaction {} completed successfully.", tx.getId());
        });
    }

    @Transactional
    public void handleTransferFailed(TransferFailedEvent event) {
        transactionRepository.findById(event.getTransactionId()).ifPresent(tx -> {
            tx.setStatus("FAILED");
            tx.setFailureReason(event.getReason());
            tx.setRetryCount(tx.getRetryCount() + 1);
            transactionRepository.save(tx);
            log.warn("Transaction {} failed (retry count: {})", tx.getId(), tx.getRetryCount());
        });
    }

    public Transaction getTransactionStatus(String transactionId) {
        Transaction transaction = transactionRepository.findById(transactionId)
                .orElseThrow(() -> new com.nnson128.common.exception.ResourceNotFoundException("Transaction not found"));
        accountClient.requireParticipant(transaction);
        return transaction;
    }
}
