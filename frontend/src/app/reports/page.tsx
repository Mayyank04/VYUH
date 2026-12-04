"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ApplicationShell } from "@/components/ApplicationShell";
import { useAuth } from "@/context/AuthContext";
import {
  deleteMyReport,
  fetchIncidentCategories,
  fetchMyReports,
  submitIncidentReport,
} from "@/lib/incidentApi";
import {
  CategoryInfo,
  IncidentCategory,
  IncidentChannel,
  IncidentPriority,
  IncidentReportCreatePayload,
  IncidentReportDetail,
  IncidentReportListItem,
  IncidentStatus,
} from "@/types/incident";
import {
  AlertCircle,
  AlertTriangle,
  ArrowRight,
  Check,
  CheckCircle2,
  Clock,
  FileSpreadsheet,
  FileText,
  HelpCircle,
  History,
  Info,
  Lock,
  PlusCircle,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Trash2,
} from "lucide-react";

export default function ReportsHubPage() {
  const { isAuthenticated, user } = useAuth();

  // Tab & workflow state
  const [activeTab, setActiveTab] = useState<"form" | "history">("form");
  const [currentStep, setCurrentStep] = useState<1 | 2 | 3 | 4>(1);
  const [categories, setCategories] = useState<CategoryInfo[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [submittedReport, setSubmittedReport] = useState<IncidentReportDetail | null>(null);

  // History state
  const [reportsList, setReportsList] = useState<IncidentReportListItem[]>([]);
  const [historyTotal, setHistoryTotal] = useState(0);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [statusFilter, setStatusFilter] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");

  // Form Fields State
  const [category, setCategory] = useState<IncidentCategory>("phishing");
  const [otherCategoryDesc, setOtherCategoryDesc] = useState("");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [incidentDate, setIncidentDate] = useState("");
  const [ongoing, setOngoing] = useState(false);

  const [channel, setChannel] = useState<IncidentChannel>("sms");
  const [affectedService, setAffectedService] = useState("");
  const [suspectedSender, setSuspectedSender] = useState("");
  const [messageContent, setMessageContent] = useState("");
  const [targetUrl, setTargetUrl] = useState("");

  const [financialLossOccurred, setFinancialLossOccurred] = useState(false);
  const [lossAmount, setLossAmount] = useState<string>("");
  const [paymentMethod, setPaymentMethod] = useState("");
  const [accountAccessAffected, setAccountAccessAffected] = useState(false);
  const [personalDataExposed, setPersonalDataExposed] = useState(false);
  const [deviceAffected, setDeviceAffected] = useState("");
  const [contactPhone, setContactPhone] = useState("");
  const [contactEmail, setContactEmail] = useState("");

  // Load categories and initial history
  useEffect(() => {
    fetchIncidentCategories()
      .then(setCategories)
      .catch(() => {});
  }, []);

  const loadHistory = async () => {
    if (!isAuthenticated) return;
    try {
      setHistoryLoading(true);
      const res = await fetchMyReports(1, 15, statusFilter || undefined, categoryFilter || undefined);
      setReportsList(res.items);
      setHistoryTotal(res.total);
    } catch {
      // Non-blocking
    } finally {
      setHistoryLoading(false);
    }
  };

  useEffect(() => {
    if (isAuthenticated) {
      loadHistory();
    }
  }, [isAuthenticated, statusFilter, categoryFilter]);

  // Validation per step
  const handleNextStep = () => {
    setErrorMessage(null);
    if (currentStep === 1) {
      if (!title.trim() || title.length < 3) {
        setErrorMessage("Please enter a short descriptive incident title (at least 3 characters).");
        return;
      }
      if (!description.trim() || description.length < 10) {
        setErrorMessage("Please describe what happened in a few sentences (at least 10 characters).");
        return;
      }
      setCurrentStep(2);
    } else if (currentStep === 2) {
      setCurrentStep(3);
    } else if (currentStep === 3) {
      setCurrentStep(4);
    }
  };

  // Submit report
  const handleSubmitReport = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage(null);
    setIsLoading(true);

    try {
      const payload: IncidentReportCreatePayload = {
        category,
        category_other_description: category === "other" ? otherCategoryDesc.trim() || undefined : undefined,
        title: title.trim(),
        description: description.trim(),
        incident_time: incidentDate ? new Date(incidentDate).toISOString() : undefined,
        ongoing,
        channel,
        affected_service: affectedService.trim() || undefined,
        suspected_sender: suspectedSender.trim() || undefined,
        message_content: messageContent.trim() || undefined,
        target_url: targetUrl.trim() || undefined,
        financial_loss_occurred: financialLossOccurred,
        estimated_loss_amount: financialLossOccurred && lossAmount ? parseFloat(lossAmount) : undefined,
        currency: "INR",
        payment_method: paymentMethod.trim() || undefined,
        account_access_affected: accountAccessAffected,
        personal_data_exposed: personalDataExposed,
        device_affected: deviceAffected.trim() || undefined,
        contact_phone: contactPhone.trim() || undefined,
        contact_email: contactEmail.trim() || undefined,
      };

      const result = await submitIncidentReport(payload);
      setSubmittedReport(result);
      if (isAuthenticated) {
        await loadHistory();
      }
    } catch (err: unknown) {
      setErrorMessage(err instanceof Error ? err.message : "Failed to register incident report.");
    } finally {
      setIsLoading(false);
    }
  };

  const handleResetForm = () => {
    setSubmittedReport(null);
    setCurrentStep(1);
    setTitle("");
    setDescription("");
    setIncidentDate("");
    setOngoing(false);
    setAffectedService("");
    setSuspectedSender("");
    setMessageContent("");
    setTargetUrl("");
    setFinancialLossOccurred(false);
    setLossAmount("");
    setPaymentMethod("");
    setAccountAccessAffected(false);
    setPersonalDataExposed(false);
    setDeviceAffected("");
    setContactPhone("");
    setContactEmail("");
    setErrorMessage(null);
  };

  const handleDeleteReport = async (id: string) => {
    if (!confirm("Are you sure you want to delete this incident report?")) return;
    try {
      await deleteMyReport(id);
      await loadHistory();
    } catch (err: unknown) {
      setErrorMessage(err instanceof Error ? err.message : "Failed to delete report.");
    }
  };

  // Status and Priority Badges
  const getStatusBadge = (st: IncidentStatus) => {
    const label = `[${st.replace("_", " ").toUpperCase()}]`;
    if (st === "resolved" || st === "closed") {
      return (
        <span className="font-mono text-[10px] px-2 py-0.5 rounded-sm bg-vyuh-verdict-clean/20 text-vyuh-verdict-clean border border-vyuh-verdict-clean/40 font-bold">
          {label}
        </span>
      );
    }
    if (st === "under_review" || st === "escalated") {
      return (
        <span className="font-mono text-[10px] px-2 py-0.5 rounded-sm bg-vyuh-verdict-high/20 text-vyuh-verdict-high border border-vyuh-verdict-high/40 font-bold">
          {label}
        </span>
      );
    }
    if (st === "triage" || st === "needs_information") {
      return (
        <span className="font-mono text-[10px] px-2 py-0.5 rounded-sm bg-vyuh-verdict-suspicious/20 text-vyuh-verdict-suspicious border border-vyuh-verdict-suspicious/40 font-bold">
          {label}
        </span>
      );
    }
    return (
      <span className="font-mono text-[10px] px-2 py-0.5 rounded-sm bg-vyuh-accent/15 text-vyuh-accent border border-vyuh-accent/40 font-bold">
        {label}
      </span>
    );
  };

  const getPriorityBadge = (prio: IncidentPriority) => {
    const label = `[${prio.toUpperCase()}]`;
    if (prio === "urgent") {
      return <span className="font-mono text-[10px] px-1.5 py-0.5 rounded-sm bg-vyuh-verdict-critical/20 text-vyuh-verdict-critical border border-vyuh-verdict-critical/40 font-bold">{label}</span>;
    }
    if (prio === "high") {
      return <span className="font-mono text-[10px] px-1.5 py-0.5 rounded-sm bg-vyuh-verdict-high/20 text-vyuh-verdict-high border border-vyuh-verdict-high/40 font-bold">{label}</span>;
    }
    if (prio === "normal") {
      return <span className="font-mono text-[10px] px-1.5 py-0.5 rounded-sm bg-vyuh-surface text-vyuh-text-secondary border border-vyuh-border-hairline font-bold">{label}</span>;
    }
    return <span className="font-mono text-[10px] px-1.5 py-0.5 rounded-sm bg-vyuh-surface text-vyuh-text-muted border border-vyuh-border-hairline font-bold">{label}</span>;
  };

  return (
    <ApplicationShell>
      <div className="space-y-6 max-w-5xl mx-auto">
        {/* Module Header */}
        <div className="border border-vyuh-border-hairline bg-vyuh-elevated rounded-sm p-4 sm:p-5 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="flex items-center space-x-2">
              <span className="text-[10px] font-mono font-bold px-1.5 py-0.5 rounded-sm bg-vyuh-accent/15 border border-vyuh-accent/40 text-vyuh-accent">
                PHASE 4 ACTIVE
              </span>
              <span className="text-[11px] font-mono text-vyuh-text-muted">
                STRUCTURED INCIDENT INTAKE & TRIAGE
              </span>
            </div>
            <h1 className="text-xl sm:text-2xl font-bold tracking-tight text-vyuh-text-primary">
              Incident Reporting & Fraud Intake Desk
            </h1>
            <p className="text-xs text-vyuh-text-secondary font-mono">
              Supportive citizen fraud reporting &bull; Automatic indicator extraction &bull; Privacy by design &bull; Operator triage queue
            </p>
          </div>

          <div className="flex items-center space-x-2">
            <button
              type="button"
              onClick={() => {
                setActiveTab("form");
                if (submittedReport) handleResetForm();
              }}
              className={`px-3 py-1.5 rounded-sm text-xs font-mono font-bold transition flex items-center space-x-1.5 border ${
                activeTab === "form"
                  ? "bg-vyuh-accent text-vyuh-base border-vyuh-accent"
                  : "bg-vyuh-surface text-vyuh-text-secondary border-vyuh-border-hairline hover:text-vyuh-text-primary"
              }`}
            >
              <PlusCircle className="w-3.5 h-3.5" />
              <span>FILE NEW REPORT</span>
            </button>

            {isAuthenticated && (
              <button
                type="button"
                onClick={() => setActiveTab("history")}
                className={`px-3 py-1.5 rounded-sm text-xs font-mono font-bold transition flex items-center space-x-1.5 border ${
                  activeTab === "history"
                    ? "bg-vyuh-accent text-vyuh-base border-vyuh-accent"
                    : "bg-vyuh-surface text-vyuh-text-secondary border-vyuh-border-hairline hover:text-vyuh-text-primary"
                }`}
              >
                <History className="w-3.5 h-3.5" />
                <span>MY REPORTS ({historyTotal})</span>
              </button>
            )}
          </div>
        </div>

        {/* Advisory & Victim Support Banner */}
        <div className="border border-vyuh-border-hairline bg-vyuh-surface rounded-sm p-3.5 flex items-start space-x-3 text-xs text-vyuh-text-secondary">
          <HelpCircle className="w-4 h-4 text-vyuh-accent shrink-0 mt-0.5" />
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-bold text-vyuh-text-primary font-mono">[NOTICE & SUPPORT] CITIZEN GUIDANCE:</span>
              <span className="text-[10px] font-mono px-1.5 py-0.2 rounded-sm bg-vyuh-elevated border border-vyuh-border-hairline text-vyuh-text-muted">
                INDEPENDENT PLATFORM
              </span>
            </div>
            <p className="leading-relaxed">
              If you have experienced digital fraud, stay calm—fraudsters use psychological pressure to deceive victims. Submitting this report helps analyze indicators and protect others.
              <strong className="text-vyuh-text-primary"> Note:</strong> VYUH is an independent threat investigation platform. If you lost funds, immediately call your bank and file a complaint on the National Cybercrime Portal at <strong className="text-vyuh-accent">cybercrime.gov.in</strong> or dial <strong className="text-vyuh-accent">1930</strong>.
            </p>
          </div>
        </div>

        {/* Tab 1: Incident Reporting Intake Form */}
        {activeTab === "form" && !submittedReport && (
          <div className="border border-vyuh-border-hairline bg-vyuh-elevated rounded-sm p-5 space-y-6">
            {/* Step Progress Bar */}
            <div className="flex items-center justify-between border-b border-vyuh-border-hairline pb-4">
              <div className="flex items-center space-x-2 sm:space-x-4">
                {[
                  { step: 1, label: "1. What Happened?" },
                  { step: 2, label: "2. How Did It Happen?" },
                  { step: 3, label: "3. Impact & Loss" },
                  { step: 4, label: "4. Review & Submit" },
                ].map((s) => (
                  <button
                    key={s.step}
                    type="button"
                    onClick={() => {
                      if (s.step < currentStep) setCurrentStep(s.step as 1 | 2 | 3 | 4);
                    }}
                    className={`text-xs font-mono font-bold flex items-center space-x-1.5 transition ${
                      currentStep === s.step
                        ? "text-vyuh-accent"
                        : currentStep > s.step
                        ? "text-vyuh-evidence-verified cursor-pointer"
                        : "text-vyuh-text-muted cursor-default"
                    }`}
                  >
                    <span className="w-5 h-5 rounded-full border flex items-center justify-center text-[10px]">
                      {currentStep > s.step ? "✓" : s.step}
                    </span>
                    <span className="hidden sm:inline">{s.label}</span>
                  </button>
                ))}
              </div>

              <span className="text-xs font-mono text-vyuh-text-muted">
                STEP {currentStep} OF 4
              </span>
            </div>

            {errorMessage && (
              <div className="p-3 rounded-sm bg-vyuh-verdict-critical/15 border border-vyuh-verdict-critical/40 text-vyuh-verdict-critical text-xs font-mono flex items-center space-x-2">
                <AlertTriangle className="w-4 h-4 shrink-0" />
                <span>{errorMessage}</span>
              </div>
            )}

            <form onSubmit={handleSubmitReport} className="space-y-5">
              {/* STEP 1: What happened? */}
              {currentStep === 1 && (
                <div className="space-y-4">
                  <div className="space-y-1.5">
                    <label htmlFor="category-select" className="block text-xs font-mono font-bold text-vyuh-text-primary">
                      1. Incident Fraud Category:
                    </label>
                    <select
                      id="category-select"
                      value={category}
                      onChange={(e) => setCategory(e.target.value as IncidentCategory)}
                      className="w-full bg-vyuh-surface border border-vyuh-border-hairline rounded-sm px-3 py-2 text-xs font-mono text-vyuh-text-code focus:outline-none focus:border-vyuh-accent"
                    >
                      {categories.map((cat) => (
                        <option key={cat.id} value={cat.id}>
                          {cat.title} — {cat.description.slice(0, 70)}...
                        </option>
                      ))}
                    </select>
                  </div>

                  {category === "other" && (
                    <div className="space-y-1.5">
                      <label htmlFor="other-category-input" className="block text-xs font-mono text-vyuh-text-secondary">
                        Please specify category:
                      </label>
                      <input
                        id="other-category-input"
                        type="text"
                        value={otherCategoryDesc}
                        onChange={(e) => setOtherCategoryDesc(e.target.value)}
                        placeholder="Briefly describe the nature of this threat"
                        className="w-full bg-vyuh-surface border border-vyuh-border-hairline rounded-sm px-3 py-2 text-xs font-mono text-vyuh-text-code focus:outline-none focus:border-vyuh-accent"
                        maxLength={255}
                      />
                    </div>
                  )}

                  <div className="space-y-1.5">
                    <label htmlFor="title-input" className="block text-xs font-mono font-bold text-vyuh-text-primary">
                      2. Short Incident Title:
                    </label>
                    <input
                      id="title-input"
                      type="text"
                      value={title}
                      onChange={(e) => setTitle(e.target.value)}
                      placeholder="e.g. Received fake SBI electricity bill threat SMS claiming power cut tonight"
                      className="w-full bg-vyuh-surface border border-vyuh-border-hairline rounded-sm px-3 py-2 text-xs font-mono text-vyuh-text-code focus:outline-none focus:border-vyuh-accent"
                      maxLength={200}
                    />
                  </div>

                  <div className="space-y-1.5">
                    <div className="flex justify-between items-center text-xs font-mono text-vyuh-text-secondary">
                      <label htmlFor="description-input" className="font-bold text-vyuh-text-primary">
                        3. Incident Narrative (What happened?):
                      </label>
                      <span>{description.length} / 15,000</span>
                    </div>
                    <textarea
                      id="description-input"
                      rows={5}
                      value={description}
                      onChange={(e) => setDescription(e.target.value)}
                      placeholder="Describe what occurred in chronological order. Include suspicious messages, links, phone numbers, or promises made by the fraudster..."
                      className="w-full bg-vyuh-surface border border-vyuh-border-hairline rounded-sm px-3 py-2 text-xs font-mono text-vyuh-text-code focus:outline-none focus:border-vyuh-accent"
                      maxLength={15000}
                    />
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2">
                    <div className="space-y-1.5">
                      <label htmlFor="incident-date-input" className="block text-xs font-mono text-vyuh-text-secondary">
                        Approximate Date & Time (Optional):
                      </label>
                      <input
                        id="incident-date-input"
                        type="datetime-local"
                        value={incidentDate}
                        onChange={(e) => setIncidentDate(e.target.value)}
                        className="w-full bg-vyuh-surface border border-vyuh-border-hairline rounded-sm px-3 py-2 text-xs font-mono text-vyuh-text-code focus:outline-none focus:border-vyuh-accent"
                      />
                    </div>

                    <div className="flex items-center space-x-2 sm:pt-6">
                      <input
                        id="ongoing-checkbox"
                        type="checkbox"
                        checked={ongoing}
                        onChange={(e) => setOngoing(e.target.checked)}
                        className="rounded border-vyuh-border-hairline bg-vyuh-surface text-vyuh-accent focus:ring-0"
                      />
                      <label htmlFor="ongoing-checkbox" className="text-xs font-mono text-vyuh-text-primary">
                        This incident or threat is actively continuing right now
                      </label>
                    </div>
                  </div>
                </div>
              )}

              {/* STEP 2: How did it happen? */}
              {currentStep === 2 && (
                <div className="space-y-4">
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    <div className="space-y-1.5">
                      <label htmlFor="channel-select" className="block text-xs font-mono font-bold text-vyuh-text-primary">
                        Communication Vector / Channel:
                      </label>
                      <select
                        id="channel-select"
                        value={channel}
                        onChange={(e) => setChannel(e.target.value as IncidentChannel)}
                        className="w-full bg-vyuh-surface border border-vyuh-border-hairline rounded-sm px-3 py-2 text-xs font-mono text-vyuh-text-code focus:outline-none focus:border-vyuh-accent"
                      >
                        <option value="sms">SMS Text Message</option>
                        <option value="phone_call">Phone Call (Voice/Vishing)</option>
                        <option value="messaging_app">WhatsApp / Telegram / Chat App</option>
                        <option value="email">Email</option>
                        <option value="social_media">Social Media (Instagram/Facebook/X)</option>
                        <option value="website">Fraudulent Website / Ad</option>
                        <option value="payment_app">Payment App (UPI/Paytm/GPay)</option>
                        <option value="online_marketplace">Online Marketplace (OLX/Quikr)</option>
                        <option value="other">Other Channel</option>
                      </select>
                    </div>

                    <div className="space-y-1.5">
                      <label htmlFor="affected-service-input" className="block text-xs font-mono text-vyuh-text-secondary">
                        Service or Entity Impersonated (Optional):
                      </label>
                      <input
                        id="affected-service-input"
                        type="text"
                        value={affectedService}
                        onChange={(e) => setAffectedService(e.target.value)}
                        placeholder="e.g. State Bank of India, Electricity Board, Police, Amazon"
                        className="w-full bg-vyuh-surface border border-vyuh-border-hairline rounded-sm px-3 py-2 text-xs font-mono text-vyuh-text-code focus:outline-none focus:border-vyuh-accent"
                        maxLength={100}
                      />
                    </div>
                  </div>

                  <div className="space-y-1.5">
                    <label htmlFor="suspected-sender-input" className="block text-xs font-mono text-vyuh-text-secondary">
                      Suspected Sender / Caller ID / Profile (Optional):
                    </label>
                    <input
                      id="suspected-sender-input"
                      type="text"
                      value={suspectedSender}
                      onChange={(e) => setSuspectedSender(e.target.value)}
                      placeholder="e.g. +91 9876543210, VK-SBIBNK, or officer-cbi@gmail.com"
                      className="w-full bg-vyuh-surface border border-vyuh-border-hairline rounded-sm px-3 py-2 text-xs font-mono text-vyuh-text-code focus:outline-none focus:border-vyuh-accent"
                      maxLength={255}
                    />
                  </div>

                  <div className="space-y-1.5">
                    <label htmlFor="target-url-input" className="block text-xs font-mono text-vyuh-text-secondary">
                      Suspicious Link or Webpage Received (Optional):
                    </label>
                    <input
                      id="target-url-input"
                      type="text"
                      value={targetUrl}
                      onChange={(e) => setTargetUrl(e.target.value)}
                      placeholder="e.g. hxxps://secure-sbi-update[.]top/verify"
                      className="w-full bg-vyuh-surface border border-vyuh-border-hairline rounded-sm px-3 py-2 text-xs font-mono text-vyuh-text-code focus:outline-none focus:border-vyuh-accent"
                      maxLength={4096}
                    />
                  </div>

                  <div className="space-y-1.5">
                    <label htmlFor="message-content-input" className="block text-xs font-mono text-vyuh-text-secondary">
                      Full Message Content or Call Transcript (Optional):
                    </label>
                    <textarea
                      id="message-content-input"
                      rows={3}
                      value={messageContent}
                      onChange={(e) => setMessageContent(e.target.value)}
                      placeholder="Paste exact SMS or chat message received..."
                      className="w-full bg-vyuh-surface border border-vyuh-border-hairline rounded-sm px-3 py-2 text-xs font-mono text-vyuh-text-code focus:outline-none focus:border-vyuh-accent"
                      maxLength={15000}
                    />
                  </div>
                </div>
              )}

              {/* STEP 3: Impact & Loss */}
              {currentStep === 3 && (
                <div className="space-y-4">
                  <div className="border border-vyuh-border-hairline bg-vyuh-surface rounded-sm p-3.5 space-y-3">
                    <div className="flex items-center space-x-2">
                      <input
                        id="loss-checkbox"
                        type="checkbox"
                        checked={financialLossOccurred}
                        onChange={(e) => setFinancialLossOccurred(e.target.checked)}
                        className="rounded border-vyuh-border-hairline bg-vyuh-elevated text-vyuh-accent focus:ring-0"
                      />
                      <label htmlFor="loss-checkbox" className="text-xs font-mono font-bold text-vyuh-text-primary">
                        Direct financial loss occurred during this incident
                      </label>
                    </div>

                    {financialLossOccurred && (
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2 pl-6">
                        <div className="space-y-1">
                          <label htmlFor="loss-amount-input" className="block text-xs font-mono text-vyuh-text-secondary">
                            Estimated Loss Amount (INR):
                          </label>
                          <input
                            id="loss-amount-input"
                            type="number"
                            min="0"
                            step="any"
                            value={lossAmount}
                            onChange={(e) => setLossAmount(e.target.value)}
                            placeholder="e.g. 25000"
                            className="w-full bg-vyuh-elevated border border-vyuh-border-hairline rounded-sm px-3 py-1.5 text-xs font-mono text-vyuh-text-code focus:outline-none focus:border-vyuh-accent"
                          />
                        </div>

                        <div className="space-y-1">
                          <label htmlFor="payment-method-input" className="block text-xs font-mono text-vyuh-text-secondary">
                            Payment Mechanism Used:
                          </label>
                          <input
                            id="payment-method-input"
                            type="text"
                            value={paymentMethod}
                            onChange={(e) => setPaymentMethod(e.target.value)}
                            placeholder="e.g. UPI, Netbanking, Credit Card"
                            className="w-full bg-vyuh-elevated border border-vyuh-border-hairline rounded-sm px-3 py-1.5 text-xs font-mono text-vyuh-text-code focus:outline-none focus:border-vyuh-accent"
                            maxLength={64}
                          />
                        </div>
                      </div>
                    )}
                  </div>

                  <div className="space-y-2">
                    <span className="block text-xs font-mono font-bold text-vyuh-text-primary">
                      Secondary Operational Impact (Select all that apply):
                    </span>
                    <div className="space-y-1.5">
                      <div className="flex items-center space-x-2">
                        <input
                          id="access-affected-checkbox"
                          type="checkbox"
                          checked={accountAccessAffected}
                          onChange={(e) => setAccountAccessAffected(e.target.checked)}
                          className="rounded border-vyuh-border-hairline bg-vyuh-surface text-vyuh-accent focus:ring-0"
                        />
                        <label htmlFor="access-affected-checkbox" className="text-xs font-mono text-vyuh-text-secondary">
                          Account access compromised (e.g. password changed, locked out of account)
                        </label>
                      </div>

                      <div className="flex items-center space-x-2">
                        <input
                          id="personal-data-checkbox"
                          type="checkbox"
                          checked={personalDataExposed}
                          onChange={(e) => setPersonalDataExposed(e.target.checked)}
                          className="rounded border-vyuh-border-hairline bg-vyuh-surface text-vyuh-accent focus:ring-0"
                        />
                        <label htmlFor="personal-data-checkbox" className="text-xs font-mono text-vyuh-text-secondary">
                          Personal credentials or identity documents were disclosed to fraudster
                        </label>
                      </div>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-2">
                    <div className="space-y-1">
                      <label htmlFor="device-affected-input" className="block text-xs font-mono text-vyuh-text-secondary">
                        Affected Device:
                      </label>
                      <input
                        id="device-affected-input"
                        type="text"
                        value={deviceAffected}
                        onChange={(e) => setDeviceAffected(e.target.value)}
                        placeholder="e.g. Android phone, Mac"
                        className="w-full bg-vyuh-surface border border-vyuh-border-hairline rounded-sm px-3 py-1.5 text-xs font-mono text-vyuh-text-code focus:outline-none focus:border-vyuh-accent"
                      />
                    </div>

                    <div className="space-y-1">
                      <label htmlFor="contact-phone-input" className="block text-xs font-mono text-vyuh-text-secondary">
                        Optional Phone for Updates:
                      </label>
                      <input
                        id="contact-phone-input"
                        type="text"
                        value={contactPhone}
                        onChange={(e) => setContactPhone(e.target.value)}
                        placeholder="Optional contact"
                        className="w-full bg-vyuh-surface border border-vyuh-border-hairline rounded-sm px-3 py-1.5 text-xs font-mono text-vyuh-text-code focus:outline-none focus:border-vyuh-accent"
                      />
                    </div>

                    <div className="space-y-1">
                      <label htmlFor="contact-email-input" className="block text-xs font-mono text-vyuh-text-secondary">
                        Optional Email for Updates:
                      </label>
                      <input
                        id="contact-email-input"
                        type="email"
                        value={contactEmail}
                        onChange={(e) => setContactEmail(e.target.value)}
                        placeholder="Optional email"
                        className="w-full bg-vyuh-surface border border-vyuh-border-hairline rounded-sm px-3 py-1.5 text-xs font-mono text-vyuh-text-code focus:outline-none focus:border-vyuh-accent"
                      />
                    </div>
                  </div>
                </div>
              )}

              {/* STEP 4: Review & Submit */}
              {currentStep === 4 && (
                <div className="space-y-4">
                  <div className="border border-vyuh-border-hairline bg-vyuh-surface rounded-sm p-4 space-y-3">
                    <h3 className="text-xs font-mono font-bold text-vyuh-text-primary uppercase tracking-wider">
                      Report Review Summary
                    </h3>

                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs font-mono">
                      <div>
                        <span className="text-vyuh-text-muted">CATEGORY:</span>{" "}
                        <strong className="text-vyuh-text-primary uppercase">[{category}]</strong>
                      </div>
                      <div>
                        <span className="text-vyuh-text-muted">CHANNEL:</span>{" "}
                        <strong className="text-vyuh-text-primary uppercase">[{channel}]</strong>
                      </div>
                      <div>
                        <span className="text-vyuh-text-muted">TITLE:</span>{" "}
                        <span className="text-vyuh-text-primary">{title}</span>
                      </div>
                      <div>
                        <span className="text-vyuh-text-muted">ONGOING:</span>{" "}
                        <span className={ongoing ? "text-vyuh-verdict-critical font-bold" : "text-vyuh-text-muted"}>
                          {ongoing ? "YES (ACTIVE)" : "NO"}
                        </span>
                      </div>
                      {financialLossOccurred && (
                        <div className="sm:col-span-2">
                          <span className="text-vyuh-text-muted">FINANCIAL LOSS:</span>{" "}
                          <strong className="text-vyuh-verdict-critical">
                            INR {lossAmount ? parseFloat(lossAmount).toLocaleString() : "Reported (amount unstated)"}
                          </strong>
                        </div>
                      )}
                    </div>

                    <div className="border-t border-vyuh-border-hairline pt-2 text-xs">
                      <span className="font-mono text-vyuh-text-muted block mb-1">NARRATIVE PREVIEW:</span>
                      <p className="font-mono text-vyuh-text-code text-[11px] leading-relaxed line-clamp-3">
                        {description}
                      </p>
                    </div>
                  </div>

                  {/* Data Minimization & Privacy Assurance */}
                  <div className="border border-vyuh-border-hairline bg-vyuh-surface rounded-sm p-3 flex items-start space-x-3 text-xs text-vyuh-text-secondary">
                    <Lock className="w-4 h-4 text-vyuh-evidence-verified shrink-0 mt-0.5" />
                    <div className="space-y-0.5">
                      <span className="font-bold text-vyuh-text-primary font-mono">
                        DATA MINIMIZATION & SECRET SANITIZATION:
                      </span>
                      <p>
                        VYUH automatically checks and redacts accidental credit card numbers, Aadhaar numbers, and raw CVVs/PINs before storage. Observables are defanged to protect analysts.
                      </p>
                    </div>
                  </div>
                </div>
              )}

              {/* Navigation Actions */}
              <div className="border-t border-vyuh-border-hairline pt-4 flex items-center justify-between">
                {currentStep > 1 ? (
                  <button
                    type="button"
                    onClick={() => setCurrentStep((currentStep - 1) as 1 | 2 | 3)}
                    className="px-4 py-2 rounded-sm border border-vyuh-border-hairline bg-vyuh-surface text-xs font-mono text-vyuh-text-secondary hover:text-vyuh-text-primary transition"
                  >
                    BACK
                  </button>
                ) : (
                  <div />
                )}

                {currentStep < 4 ? (
                  <button
                    type="button"
                    onClick={handleNextStep}
                    className="px-5 py-2 rounded-sm bg-vyuh-accent text-vyuh-base font-mono font-bold text-xs hover:bg-vyuh-accent-muted transition flex items-center space-x-1.5"
                  >
                    <span>CONTINUE</span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </button>
                ) : (
                  <button
                    type="submit"
                    disabled={isLoading}
                    className="px-6 py-2.5 rounded-sm bg-vyuh-accent text-vyuh-base font-mono font-bold text-xs hover:bg-vyuh-accent-muted disabled:opacity-50 transition flex items-center space-x-2"
                  >
                    {isLoading ? (
                      <>
                        <span className="w-3.5 h-3.5 border-2 border-vyuh-base border-t-transparent rounded-full animate-spin" />
                        <span>REGISTERING REPORT...</span>
                      </>
                    ) : (
                      <>
                        <Check className="w-3.5 h-3.5" />
                        <span>CONFIRM & SUBMIT REPORT</span>
                      </>
                    )}
                  </button>
                )}
              </div>
            </form>
          </div>
        )}

        {/* Tab 1 Success Confirmation State */}
        {activeTab === "form" && submittedReport && (
          <div className="border border-vyuh-border-hairline bg-vyuh-elevated rounded-sm p-6 space-y-6 text-center">
            <div className="w-12 h-12 rounded-full bg-vyuh-evidence-verified/20 border border-vyuh-evidence-verified/50 text-vyuh-evidence-verified flex items-center justify-center mx-auto">
              <CheckCircle2 className="w-6 h-6" />
            </div>

            <div className="space-y-2">
              <span className="text-[11px] font-mono text-vyuh-text-muted uppercase tracking-wider block">
                INCIDENT REPORT REGISTERED
              </span>
              <h2 className="text-2xl font-bold font-mono text-vyuh-accent">
                {submittedReport.report_reference}
              </h2>
              <p className="text-xs text-vyuh-text-secondary max-w-xl mx-auto leading-relaxed">
                Your report has been queued for cybersecurity triage. All network indicators ({submittedReport.indicators.length}) have been safely extracted and defanged.
              </p>
            </div>

            <div className="border border-vyuh-border-hairline bg-vyuh-surface rounded-sm p-4 max-w-lg mx-auto text-left space-y-2 text-xs font-mono">
              <div className="flex justify-between">
                <span className="text-vyuh-text-muted">INITIAL STATUS:</span>
                {getStatusBadge(submittedReport.status)}
              </div>
              <div className="flex justify-between">
                <span className="text-vyuh-text-muted">TRIAGE PRIORITY:</span>
                {getPriorityBadge(submittedReport.priority)}
              </div>
              <div className="flex justify-between">
                <span className="text-vyuh-text-muted">EXTRACTED INDICATORS:</span>
                <span className="text-vyuh-text-primary font-bold">{submittedReport.indicators.length} IOC(s)</span>
              </div>
            </div>

            <div className="flex flex-wrap items-center justify-center gap-3 pt-2">
              <Link
                href={`/reports/${submittedReport.id}`}
                className="px-5 py-2 rounded-sm bg-vyuh-accent text-vyuh-base font-mono font-bold text-xs hover:bg-vyuh-accent-muted transition"
              >
                VIEW FULL REPORT DETAILS
              </Link>
              <button
                type="button"
                onClick={handleResetForm}
                className="px-4 py-2 rounded-sm border border-vyuh-border-hairline bg-vyuh-surface text-xs font-mono text-vyuh-text-secondary hover:text-vyuh-text-primary transition"
              >
                SUBMIT ANOTHER REPORT
              </button>
            </div>
          </div>
        )}

        {/* Tab 2: Citizen Reported Incidents List */}
        {activeTab === "history" && isAuthenticated && (
          <div className="border border-vyuh-border-hairline bg-vyuh-elevated rounded-sm p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-vyuh-border-hairline pb-3">
              <div className="flex items-center space-x-2">
                <FileSpreadsheet className="w-4 h-4 text-vyuh-accent" />
                <h3 className="text-sm font-bold text-vyuh-text-primary">
                  My Reported Incidents ({historyTotal})
                </h3>
              </div>

              {/* Filter controls */}
              <div className="flex items-center space-x-2 text-xs font-mono">
                <select
                  value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value)}
                  className="bg-vyuh-surface border border-vyuh-border-hairline rounded-sm px-2 py-1 text-vyuh-text-secondary focus:outline-none"
                >
                  <option value="">All Statuses</option>
                  <option value="submitted">Submitted</option>
                  <option value="triage">Triage</option>
                  <option value="under_review">Under Review</option>
                  <option value="needs_information">Needs Info</option>
                  <option value="escalated">Escalated</option>
                  <option value="resolved">Resolved</option>
                  <option value="closed">Closed</option>
                </select>

                <button
                  type="button"
                  onClick={loadHistory}
                  disabled={historyLoading}
                  className="text-vyuh-accent hover:underline text-xs"
                >
                  {historyLoading ? "REFRESHING..." : "REFRESH"}
                </button>
              </div>
            </div>

            {reportsList.length === 0 ? (
              <div className="text-center py-8 space-y-2 text-xs font-mono text-vyuh-text-muted">
                <p>No incident reports match your criteria.</p>
                <button
                  type="button"
                  onClick={() => setActiveTab("form")}
                  className="text-vyuh-accent hover:underline"
                >
                  [CLICK TO FILE A NEW INCIDENT REPORT]
                </button>
              </div>
            ) : (
              <div className="border border-vyuh-border-hairline rounded-sm overflow-hidden">
                <table className="w-full text-left text-xs font-mono">
                  <thead className="bg-vyuh-surface border-b border-vyuh-border-hairline text-vyuh-text-muted text-[11px]">
                    <tr>
                      <th className="py-2.5 px-3">REFERENCE</th>
                      <th className="py-2.5 px-3">CATEGORY</th>
                      <th className="py-2.5 px-3">TITLE</th>
                      <th className="py-2.5 px-3">STATUS</th>
                      <th className="py-2.5 px-3">PRIORITY</th>
                      <th className="py-2.5 px-3">INDICATORS</th>
                      <th className="py-2.5 px-3">DATE</th>
                      <th className="py-2.5 px-3 text-right">ACTIONS</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-vyuh-border-hairline bg-vyuh-elevated">
                    {reportsList.map((rep) => (
                      <tr key={rep.id} className="hover:bg-vyuh-surface/40 transition">
                        <td className="py-2.5 px-3 font-bold text-vyuh-accent">
                          {rep.report_reference}
                        </td>
                        <td className="py-2.5 px-3 uppercase text-[11px] text-vyuh-text-secondary">
                          {rep.category.replace("_", " ")}
                        </td>
                        <td className="py-2.5 px-3 text-vyuh-text-primary max-w-xs truncate font-medium">
                          {rep.title}
                        </td>
                        <td className="py-2.5 px-3">{getStatusBadge(rep.status)}</td>
                        <td className="py-2.5 px-3">{getPriorityBadge(rep.priority)}</td>
                        <td className="py-2.5 px-3 text-vyuh-text-secondary">
                          {rep.indicators_count} IOC(s)
                        </td>
                        <td className="py-2.5 px-3 text-vyuh-text-muted text-[11px]">
                          {new Date(rep.submitted_at).toLocaleDateString()}
                        </td>
                        <td className="py-2.5 px-3 text-right space-x-2">
                          <Link
                            href={`/reports/${rep.id}`}
                            className="text-vyuh-accent hover:underline text-xs"
                          >
                            VIEW
                          </Link>
                          <button
                            type="button"
                            onClick={() => handleDeleteReport(rep.id)}
                            className="text-vyuh-verdict-critical hover:underline text-xs inline-flex items-center"
                            title="Delete report"
                          >
                            <Trash2 className="w-3 h-3" />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}
      </div>
    </ApplicationShell>
  );
}
