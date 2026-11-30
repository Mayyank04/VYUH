# VYUH Campaign Candidate Explainability Engine
**Deterministic Narrative Synthesis & Limitations Disclosure**
*Phase 7 Specification*

---

## 1. Principles of Explainable Threat Intelligence

VYUH enforces strict explainability standards:
1. **Zero Black-Box Attribution:** Clusters are never justified by arbitrary neural network weights or hidden similarity coefficients.
2. **Real Observable References:** Explanations cite actual incident report references (`VYUH-YYYY-XXXXXX`) and canonical entity display values.
3. **Mandatory Limitations Disclosure:** Every candidate explanation explicitly informs analysts of investigative boundaries, data gaps, and non-attribution rules.
4. **No Synthetic Guilt:** Descriptions remain purely factual and technical.

---

## 2. Explanation Formats & Generated Examples

### Example 1: Shared Financial Identifier (High Confidence)
```
Explanation Text:
"This candidate cluster connects 3 independent incident reports (VYUH-2026-CAMP01, VYUH-2026-CAMP02, VYUH-2026-CAMP03) sharing the validated indicator 'fraudster[@]okaxis' (upi_id). The indicator was extracted directly from citizen report evidence. Common reported fraud categories include: upi_payment_fraud, electricity_bill_fraud."

Limitations Notice:
"This candidate represents shared technical infrastructure observed across incident submissions. It establishes infrastructure correlation only, and does not provide legal proof of attribution, common ownership, or criminal responsibility."
```

### Example 2: Shared Phishing Domain (Moderate Confidence)
```
Explanation Text:
"This candidate cluster connects 2 independent incident reports (VYUH-2026-000142, VYUH-2026-000145) sharing the validated indicator 'sbi-kyc-verification[.]net' (domain). Extracted URLs co-occur alongside brand impersonation of 'State Bank of India'."

Limitations Notice:
"Domain ownership and DNS hosting records may change over time. Independent forensic corroboration is required before confirming campaign attribution."
```

### Example 3: Low-Specificity Supporting Caveat
```
Explanation Text:
"Attached hosting IP (198.51.100.42) was observed across member reports. It is included as supporting infrastructure context."

Limitations Notice:
"Caveat: Shared hosting or cloud infrastructure IP addresses may host unrelated benign and malicious services simultaneously. Generic infrastructure alone is insufficient for campaign formation."
```
