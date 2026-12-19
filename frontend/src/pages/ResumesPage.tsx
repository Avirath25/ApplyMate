import React, { useEffect, useState } from 'react';
import { Upload, Download, Trash2, Star, Sparkles, FileText, CheckCircle2 } from 'lucide-react';
import { apiClient } from '../api/client';

const RESUME_LABELS = [
  'Software Developer Resume',
  'Software Testing Resume',
  'Data Analyst Resume',
  'Internship Resume',
  'General Resume',
];

export function ResumesPage() {
  const [resumes, setResumes] = useState<any[]>([]);
  const [documents, setDocuments] = useState<any[]>([]);
  const [label, setLabel] = useState(RESUME_LABELS[0]);
  const [isDefault, setIsDefault] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [extractedPreview, setExtractedPreview] = useState<any>(null);
  const [feedback, setFeedback] = useState('');

  const loadAll = async () => {
    const [rRes, dRes] = await Promise.all([apiClient.get('/resumes'), apiClient.get('/documents')]);
    setResumes(rRes.data);
    setDocuments(dRes.data);
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleResumeUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setFeedback('');
    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('label', label);
      formData.append('is_default', String(isDefault));
      const { data: uploaded } = await apiClient.post('/resumes/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setFeedback('Resume uploaded! Review the extracted details below and confirm to save to your profile.');
      loadAll();
      if (uploaded?.id) {
        await extractResume(uploaded.id);
      }
    } catch (err: any) {
      setFeedback(err.response?.data?.detail || 'Upload failed.');
    } finally {
      setUploading(false);
      e.target.value = '';
    }
  };

  const handleDocUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const formData = new FormData();
    formData.append('file', file);
    formData.append('category', 'Academic / Certificate');
    formData.append('title', file.name);
    await apiClient.post('/documents/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    loadAll();
    e.target.value = '';
  };

  const setDefaultResume = async (id: string) => {
    await apiClient.patch(`/resumes/${id}`, { is_default: true });
    loadAll();
  };

  const deleteResume = async (id: string) => {
    await apiClient.delete(`/resumes/${id}`);
    loadAll();
  };

  const extractResume = async (id: string) => {
    const { data } = await apiClient.post(`/resumes/${id}/extract`);
    setExtractedPreview(data.extracted);
  };

  const applyExtractedToProfile = async () => {
    if (!extractedPreview) return;
    const patch: any = {};

    const personal: any = {};
    if (extractedPreview.name) {
      personal.full_name = extractedPreview.name;
      const parts = String(extractedPreview.name).trim().split(/\s+/);
      personal.first_name = parts[0] || '';
      personal.last_name = parts.length > 1 ? parts[parts.length - 1] : '';
    }
    if (extractedPreview.email) personal.email = extractedPreview.email;
    if (extractedPreview.phone) personal.primary_mobile = extractedPreview.phone;
    if (extractedPreview.date_of_birth) personal.date_of_birth = extractedPreview.date_of_birth;
    if (extractedPreview.city) personal.city = extractedPreview.city;
    if (Object.keys(personal).length > 0) patch.personal = personal;

    const academic: any = {};
    if (extractedPreview.usn) academic.usn = extractedPreview.usn;
    if (extractedPreview.college_name) academic.college_name = extractedPreview.college_name;
    if (extractedPreview.degree) academic.degree = extractedPreview.degree;
    if (extractedPreview.branch) academic.branch = extractedPreview.branch;
    if (extractedPreview.graduation_year) academic.graduation_year = Number(extractedPreview.graduation_year);
    if (extractedPreview.cgpa !== null && extractedPreview.cgpa !== undefined && extractedPreview.cgpa !== '') {
      academic.cgpa = Number(extractedPreview.cgpa);
    }
    if (Object.keys(academic).length > 0) patch.academic = academic;

    const prevEdu: any = {};
    if (extractedPreview.tenth_marks) {
      prevEdu.tenth = { percentage_or_cgpa: String(extractedPreview.tenth_marks) };
    }
    if (extractedPreview.twelfth_marks !== null && extractedPreview.twelfth_marks !== undefined && extractedPreview.twelfth_marks !== '') {
      prevEdu.twelfth = { percentage: Number(extractedPreview.twelfth_marks) };
    }
    if (Object.keys(prevEdu).length > 0) patch.previous_education = prevEdu;

    if (
      extractedPreview.skills?.length ||
      extractedPreview.programming_languages?.length ||
      extractedPreview.frameworks?.length ||
      extractedPreview.databases?.length
    ) {
      patch.professional = {
        technical_skills: extractedPreview.skills || [],
        programming_languages: extractedPreview.programming_languages || [],
        frameworks: extractedPreview.frameworks || [],
        databases: extractedPreview.databases || [],
      };
    }
    if (extractedPreview.linkedin_url || extractedPreview.github_url) {
      patch.online_profiles = {
        ...(extractedPreview.linkedin_url ? { linkedin_url: extractedPreview.linkedin_url } : {}),
        ...(extractedPreview.github_url ? { github_url: extractedPreview.github_url } : {}),
      };
    }

    await apiClient.patch('/profile', patch);

    // Save extracted projects & certifications into their dedicated collections (avoiding duplicates)
    const existingProjsRes = await apiClient.get('/profile/projects');
    const existingTitles = new Set((existingProjsRes.data || []).map((ep: any) => String(ep.title || '').toLowerCase()));
    for (const p of extractedPreview.projects || []) {
      if (p?.title && !existingTitles.has(String(p.title).toLowerCase())) {
        await apiClient.post('/profile/projects', {
          title: p.title,
          description: p.description || '',
          tech_stack: p.tech_stack || [],
        });
      }
    }
    for (const c of extractedPreview.certifications || []) {
      if (c?.name) {
        await apiClient.post('/profile/certifications', {
          name: c.name,
          issuer: c.issuer || 'Verified',
        });
      }
    }

    setExtractedPreview(null);
    setFeedback('All confirmed resume details, categorized skills, projects, and certifications have been saved to your Profile!');
  };

  const downloadFile = async (url: string, filename: string) => {
    const resp = await apiClient.get(url, { responseType: 'blob' });
    const blobUrl = window.URL.createObjectURL(new Blob([resp.data]));
    const link = document.createElement('a');
    link.href = blobUrl;
    link.download = filename;
    link.click();
    window.URL.revokeObjectURL(blobUrl);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Resume &amp; Documents</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Manage multiple resume versions, extract skills for review, and store marks cards.
        </p>
      </div>

      {feedback && (
        <div className="p-3 rounded-xl bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 text-sm flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4" /> {feedback}
        </div>
      )}

      {/* Upload Resume Card */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-4">
        <h2 className="font-semibold text-base">Upload New Resume (PDF / DOC / DOCX)</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 items-center">
          <select
            value={label}
            onChange={(e) => setLabel(e.target.value)}
            className="px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm"
          >
            {RESUME_LABELS.map((l) => (
              <option key={l} value={l}>{l}</option>
            ))}
          </select>

          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={isDefault} onChange={(e) => setIsDefault(e.target.checked)} />
            Set as default resume
          </label>

          <label className="cursor-pointer px-4 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-semibold flex items-center justify-center gap-2">
            <Upload className="w-4 h-4" />
            {uploading ? 'Uploading...' : 'Choose Resume File'}
            <input type="file" accept=".pdf,.doc,.docx" className="hidden" onChange={handleResumeUpload} />
          </label>
        </div>
      </div>

      {/* Extracted Verification Modal */}
      {extractedPreview && (
        <div className="bg-indigo-50 dark:bg-indigo-950/40 border border-indigo-200 dark:border-indigo-800 rounded-2xl p-6 space-y-4">
          <h3 className="font-semibold text-indigo-900 dark:text-indigo-200 flex items-center gap-2">
            <Sparkles className="w-4 h-4" /> Verify Extracted Resume Details
          </h3>
          <p className="text-xs text-slate-600 dark:text-slate-300">
            Review or edit any extracted fields below, then click <strong>Confirm &amp; Save to Profile</strong> to update your profile and dashboard.
          </p>
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3 text-xs">
            <ExtractInput label="Full Name" value={extractedPreview.name} onChange={(v) => setExtractedPreview({ ...extractedPreview, name: v })} />
            <ExtractInput label="Email" value={extractedPreview.email} onChange={(v) => setExtractedPreview({ ...extractedPreview, email: v })} />
            <ExtractInput label="Mobile Number" value={extractedPreview.phone} onChange={(v) => setExtractedPreview({ ...extractedPreview, phone: v })} />
            <ExtractInput label="Date of Birth" value={extractedPreview.date_of_birth} onChange={(v) => setExtractedPreview({ ...extractedPreview, date_of_birth: v })} />
            <ExtractInput label="USN / ID" value={extractedPreview.usn} onChange={(v) => setExtractedPreview({ ...extractedPreview, usn: v })} />
            <ExtractInput label="College" value={extractedPreview.college_name} onChange={(v) => setExtractedPreview({ ...extractedPreview, college_name: v })} />
            <ExtractInput label="Degree" value={extractedPreview.degree} onChange={(v) => setExtractedPreview({ ...extractedPreview, degree: v })} />
            <ExtractInput label="Branch" value={extractedPreview.branch} onChange={(v) => setExtractedPreview({ ...extractedPreview, branch: v })} />
            <ExtractInput label="Graduation Year" value={extractedPreview.graduation_year} onChange={(v) => setExtractedPreview({ ...extractedPreview, graduation_year: v })} />
            <ExtractInput label="CGPA" value={extractedPreview.cgpa} onChange={(v) => setExtractedPreview({ ...extractedPreview, cgpa: v })} />
            <ExtractInput label="10th Marks (%)" value={extractedPreview.tenth_marks} onChange={(v) => setExtractedPreview({ ...extractedPreview, tenth_marks: v })} />
            <ExtractInput label="PU / 12th Marks (%)" value={extractedPreview.twelfth_marks} onChange={(v) => setExtractedPreview({ ...extractedPreview, twelfth_marks: v })} />
            <ExtractInput label="LinkedIn URL" value={extractedPreview.linkedin_url} onChange={(v) => setExtractedPreview({ ...extractedPreview, linkedin_url: v })} />
            <ExtractInput label="GitHub URL" value={extractedPreview.github_url} onChange={(v) => setExtractedPreview({ ...extractedPreview, github_url: v })} />
            <ExtractInput
              label="Programming Languages"
              value={(extractedPreview.programming_languages || []).join(', ')}
              onChange={(v) => setExtractedPreview({ ...extractedPreview, programming_languages: v.split(',').map((s: string) => s.trim()).filter(Boolean) })}
            />
            <ExtractInput
              label="Frameworks"
              value={(extractedPreview.frameworks || []).join(', ')}
              onChange={(v) => setExtractedPreview({ ...extractedPreview, frameworks: v.split(',').map((s: string) => s.trim()).filter(Boolean) })}
            />
            <ExtractInput
              label="Databases & Tools"
              value={(extractedPreview.databases || []).join(', ')}
              onChange={(v) => setExtractedPreview({ ...extractedPreview, databases: v.split(',').map((s: string) => s.trim()).filter(Boolean) })}
            />
            <ExtractInput
              label="All Technical Skills"
              value={(extractedPreview.skills || []).join(', ')}
              onChange={(v) => setExtractedPreview({ ...extractedPreview, skills: v.split(',').map((s: string) => s.trim()).filter(Boolean) })}
            />
          </div>
          {(extractedPreview.projects?.length > 0 || extractedPreview.certifications?.length > 0) && (
            <div className="text-xs space-y-1 bg-white/70 dark:bg-slate-900/60 p-3 rounded-xl">
              {extractedPreview.projects?.length > 0 && (
                <div><strong>Projects Detected:</strong> {extractedPreview.projects.map((p: any) => p.title).join(' • ')}</div>
              )}
              {extractedPreview.certifications?.length > 0 && (
                <div><strong>Certifications Detected:</strong> {extractedPreview.certifications.map((c: any) => c.name).join(' • ')}</div>
              )}
            </div>
          )}
          <div className="flex gap-2 pt-2">
            <button onClick={applyExtractedToProfile} className="px-4 py-2 rounded-xl bg-indigo-600 text-white text-sm font-semibold">
              Confirm &amp; Save to Profile
            </button>
            <button onClick={() => setExtractedPreview(null)} className="px-4 py-2 rounded-xl bg-slate-200 dark:bg-slate-800 text-sm">
              Cancel
            </button>
          </div>
        </div>
      )}

      {/* Resumes List */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-3">
        <h2 className="font-semibold text-base">Saved Resumes</h2>
        {resumes.length === 0 ? (
          <p className="text-sm text-slate-500">No resumes uploaded yet.</p>
        ) : (
          <div className="space-y-3">
            {resumes.map((r) => (
              <div key={r.id} className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div className="flex items-start gap-3">
                  <FileText className="w-5 h-5 text-indigo-600 mt-0.5" />
                  <div>
                    <div className="font-semibold text-sm flex items-center gap-2">
                      {r.original_filename}
                      {r.is_default && (
                        <span className="px-2 py-0.5 rounded-full text-[11px] bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300">
                          Default
                        </span>
                      )}
                    </div>
                    <div className="text-xs text-slate-500">{r.label} • {(r.size_bytes / 1024).toFixed(1)} KB</div>
                  </div>
                </div>
                <div className="flex flex-wrap gap-2">
                  {!r.is_default && (
                    <button onClick={() => setDefaultResume(r.id)} className="px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 text-xs font-medium flex items-center gap-1">
                      <Star className="w-3.5 h-3.5" /> Set Default
                    </button>
                  )}
                  <button onClick={() => extractResume(r.id)} className="px-3 py-1.5 rounded-lg bg-indigo-50 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300 text-xs font-medium flex items-center gap-1">
                    <Sparkles className="w-3.5 h-3.5" /> Extract Info
                  </button>
                  <button onClick={() => downloadFile(`/resumes/${r.id}/download`, r.original_filename)} className="px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 text-xs font-medium flex items-center gap-1">
                    <Download className="w-3.5 h-3.5" /> Download
                  </button>
                  <button onClick={() => deleteResume(r.id)} className="px-3 py-1.5 rounded-lg text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/40 text-xs font-medium flex items-center gap-1">
                    <Trash2 className="w-3.5 h-3.5" /> Delete
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Supporting Documents */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="font-semibold text-base">Supporting Documents (Marks Cards, Certificates)</h2>
          <label className="cursor-pointer px-3.5 py-2 rounded-xl border border-indigo-600 text-indigo-600 text-xs font-semibold flex items-center gap-1.5">
            <Upload className="w-3.5 h-3.5" /> Upload Document
            <input type="file" accept=".pdf,.doc,.docx,.png,.jpg,.jpeg" className="hidden" onChange={handleDocUpload} />
          </label>
        </div>
        {documents.length === 0 ? (
          <p className="text-sm text-slate-500">No supporting documents uploaded.</p>
        ) : (
          <div className="space-y-2">
            {documents.map((d) => (
              <div key={d.id} className="p-3 rounded-xl border border-slate-200 dark:border-slate-800 flex items-center justify-between">
                <div className="text-sm font-medium">{d.title} <span className="text-xs text-slate-500">({d.category})</span></div>
                <div className="flex gap-2">
                  <button onClick={() => downloadFile(`/documents/${d.id}/download`, d.original_filename)} className="text-xs text-indigo-600 hover:underline">Download</button>
                  <button onClick={() => apiClient.delete(`/documents/${d.id}`).then(loadAll)} className="text-xs text-rose-600 hover:underline">Delete</button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

function ExtractInput({ label, value, onChange }: { label: string; value: any; onChange: (v: string) => void }) {
  return (
    <div>
      <label className="block font-medium text-slate-700 dark:text-slate-300 mb-1">{label}</label>
      <input
        value={value ?? ''}
        onChange={(e) => onChange(e.target.value)}
        placeholder="Not detected"
        className="w-full px-2.5 py-1.5 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs"
      />
    </div>
  );
}
