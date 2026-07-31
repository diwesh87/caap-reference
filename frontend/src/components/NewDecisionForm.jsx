import { useState } from "react";
import { api } from "../api";

const DEFAULTS = {
  candidate_ref: "",
  years_experience: 5,
  skills: "python, sql",
  education_level: "bachelor",
  certifications: "",
  prior_titles: "Engineer",
  portfolio_url_present: false,
};

export function NewDecisionForm({ onCreated }) {
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState(DEFAULTS);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  function update(field, value) {
    setForm((f) => ({ ...f, [field]: value }));
  }

  async function submit(e) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      const payload = {
        candidate_ref: form.candidate_ref || `MANUAL-${Date.now()}`,
        years_experience: Number(form.years_experience),
        skills: form.skills.split(",").map((s) => s.trim()).filter(Boolean),
        education_level: form.education_level,
        certifications: form.certifications.split(",").map((s) => s.trim()).filter(Boolean),
        prior_titles: form.prior_titles.split(",").map((s) => s.trim()).filter(Boolean),
        portfolio_url_present: form.portfolio_url_present,
      };
      const decision = await api.createDecision(payload);
      onCreated(decision);
      setForm(DEFAULTS);
      setOpen(false);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  if (!open) {
    return (
      <section className="panel">
        <button onClick={() => setOpen(true)}>+ Submit synthetic resume</button>
      </section>
    );
  }

  return (
    <section className="panel">
      <h2>Submit synthetic resume</h2>
      <form className="decision-form" onSubmit={submit}>
        <label>
          Candidate ref
          <input value={form.candidate_ref} onChange={(e) => update("candidate_ref", e.target.value)} placeholder="auto-generated if blank" />
        </label>
        <label>
          Years experience
          <input type="number" min="0" value={form.years_experience} onChange={(e) => update("years_experience", e.target.value)} />
        </label>
        <label>
          Skills (comma-separated)
          <input value={form.skills} onChange={(e) => update("skills", e.target.value)} />
        </label>
        <label>
          Education level
          <select value={form.education_level} onChange={(e) => update("education_level", e.target.value)}>
            {["none", "high_school", "associate", "bachelor", "master", "phd"].map((lvl) => (
              <option key={lvl} value={lvl}>{lvl}</option>
            ))}
          </select>
        </label>
        <label>
          Certifications (comma-separated)
          <input value={form.certifications} onChange={(e) => update("certifications", e.target.value)} />
        </label>
        <label>
          Prior titles (comma-separated)
          <input value={form.prior_titles} onChange={(e) => update("prior_titles", e.target.value)} />
        </label>
        <label className="checkbox-label">
          <input type="checkbox" checked={form.portfolio_url_present} onChange={(e) => update("portfolio_url_present", e.target.checked)} />
          Portfolio present
        </label>
        <div className="decision-form__actions">
          <button type="submit" disabled={submitting}>{submitting ? "Submitting…" : "Run pipeline"}</button>
          <button type="button" onClick={() => setOpen(false)}>Cancel</button>
        </div>
        {error && <p className="error">{error}</p>}
      </form>
    </section>
  );
}
