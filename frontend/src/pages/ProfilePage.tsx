import React, { useEffect, useState } from 'react';
import { CheckCircle2, Plus, Trash2, Save, Eye } from 'lucide-react';
import { apiClient } from '../api/client';

const TABS = [
  'Personal',
  'Academic',
  'Previous Education',
  'Skills & Experience',
  'Online Profiles',
  'Preferences',
  'Preview',
] as const;

export function ProfilePage() {
  const [activeTab, setActiveTab] = useState<(typeof TABS)[number]>('Personal');
  const [profile, setProfile] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [feedback, setFeedback] = useState('');

  // Project / Cert quick add states
  const [newProj, setNewProj] = useState({ title: '', description: '', tech_stack: '' });
  const [newCert, setNewCert] = useState({ name: '', issuer: '' });

  const loadProfile = async () => {
    const { data } = await apiClient.get('/profile');
    setProfile(data);
    setLoading(false);
  };

  useEffect(() => {
    loadProfile();
  }, []);

  const saveSection = async (sectionKey: string, sectionData: any) => {
    setSaving(true);
    setFeedback('');
    try {
      const { data } = await apiClient.patch('/profile', { [sectionKey]: sectionData });
      setProfile(data);
      setFeedback('Profile saved successfully!');
      setTimeout(() => setFeedback(''), 3000);
    } finally {
      setSaving(false);
    }
  };

  const addProject = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newProj.title.trim()) return;
    await apiClient.post('/profile/projects', {
      title: newProj.title,
      description: newProj.description,
      tech_stack: newProj.tech_stack.split(',').map((s) => s.trim()).filter(Boolean),
    });
    setNewProj({ title: '', description: '', tech_stack: '' });
    loadProfile();
  };

  const deleteProject = async (id: string) => {
    await apiClient.delete(`/profile/projects/${id}`);
    loadProfile();
  };

  const addCert = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newCert.name.trim() || !newCert.issuer.trim()) return;
    await apiClient.post('/profile/certifications', newCert);
    setNewCert({ name: '', issuer: '' });
    loadProfile();
  };

  const deleteCert = async (id: string) => {
    await apiClient.delete(`/profile/certifications/${id}`);
    loadProfile();
  };

  if (loading || !profile) {
    return <div className="p-8 text-center text-slate-500">Loading profile...</div>;
  }

  const updateField = (section: string, key: string, value: any) => {
    setProfile((prev: any) => ({
      ...prev,
      [section]: { ...(prev[section] || {}), [key]: value },
    }));
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">My Student Profile</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Completion: <strong>{profile.completion?.completion_percentage ?? 0}%</strong>
          </p>
        </div>
        {feedback && (
          <div className="flex items-center gap-1.5 text-sm font-medium text-emerald-600 bg-emerald-50 dark:bg-emerald-950/40 px-3 py-1.5 rounded-xl">
            <CheckCircle2 className="w-4 h-4" /> {feedback}
          </div>
        )}
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-slate-200 dark:border-slate-800 pb-3">
        {TABS.map((tab) => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab)}
            className={`px-3.5 py-2 rounded-xl text-sm font-medium transition ${
              activeTab === tab
                ? 'bg-indigo-600 text-white'
                : 'bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-300'
            }`}
          >
            {tab}
          </button>
        ))}
      </div>

      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-6">
        {activeTab === 'Personal' && (
          <div className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <Field label="Full Name" value={profile.personal?.full_name} onChange={(v) => updateField('personal', 'full_name', v)} />
              <Field label="First Name" value={profile.personal?.first_name} onChange={(v) => updateField('personal', 'first_name', v)} />
              <Field label="Middle Name" value={profile.personal?.middle_name} onChange={(v) => updateField('personal', 'middle_name', v)} />
              <Field label="Last Name" value={profile.personal?.last_name} onChange={(v) => updateField('personal', 'last_name', v)} />
              <Field label="Date of Birth" type="date" value={profile.personal?.date_of_birth} onChange={(v) => updateField('personal', 'date_of_birth', v)} />
              <Field label="Gender (Optional)" value={profile.personal?.gender} onChange={(v) => updateField('personal', 'gender', v)} />
              <Field label="Primary Email" value={profile.personal?.email} onChange={(v) => updateField('personal', 'email', v)} />
              <Field label="Alternate Email" value={profile.personal?.alternate_email} onChange={(v) => updateField('personal', 'alternate_email', v)} />
              <Field label="Primary Mobile" value={profile.personal?.primary_mobile} onChange={(v) => updateField('personal', 'primary_mobile', v)} />
              <Field label="Alternate Mobile" value={profile.personal?.alternate_mobile} onChange={(v) => updateField('personal', 'alternate_mobile', v)} />
              <Field label="City" value={profile.personal?.city} onChange={(v) => updateField('personal', 'city', v)} />
              <Field label="State" value={profile.personal?.state} onChange={(v) => updateField('personal', 'state', v)} />
              <Field label="Country" value={profile.personal?.country} onChange={(v) => updateField('personal', 'country', v)} />
              <Field label="PIN Code" value={profile.personal?.pin_code} onChange={(v) => updateField('personal', 'pin_code', v)} />
            </div>
            <Field label="Current Address" value={profile.personal?.current_address} onChange={(v) => updateField('personal', 'current_address', v)} />
            <Field label="Permanent Address" value={profile.personal?.permanent_address} onChange={(v) => updateField('personal', 'permanent_address', v)} />
            <SaveButton saving={saving} onClick={() => saveSection('personal', profile.personal)} />
          </div>
        )}

        {activeTab === 'Academic' && (
          <div className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <Field label="USN / Registration Number" value={profile.academic?.usn} onChange={(v) => updateField('academic', 'usn', v)} />
              <Field label="College Name" value={profile.academic?.college_name} onChange={(v) => updateField('academic', 'college_name', v)} />
              <Field label="University Name" value={profile.academic?.university_name} onChange={(v) => updateField('academic', 'university_name', v)} />
              <Field label="Degree (e.g. B.E., B.Tech)" value={profile.academic?.degree} onChange={(v) => updateField('academic', 'degree', v)} />
              <Field label="Course" value={profile.academic?.course} onChange={(v) => updateField('academic', 'course', v)} />
              <Field label="Branch / Department" value={profile.academic?.branch} onChange={(v) => updateField('academic', 'branch', v)} />
              <Field label="Current Semester" type="number" value={profile.academic?.current_semester} onChange={(v) => updateField('academic', 'current_semester', v ? Number(v) : null)} />
              <Field label="Graduation Year" type="number" value={profile.academic?.graduation_year} onChange={(v) => updateField('academic', 'graduation_year', v ? Number(v) : null)} />
              <Field label="CGPA" type="number" step="0.01" value={profile.academic?.cgpa} onChange={(v) => updateField('academic', 'cgpa', v ? Number(v) : null)} />
              <Field label="Percentage (%)" type="number" step="0.01" value={profile.academic?.percentage} onChange={(v) => updateField('academic', 'percentage', v ? Number(v) : null)} />
              <Field label="Active Backlogs" type="number" value={profile.academic?.active_backlogs} onChange={(v) => updateField('academic', 'active_backlogs', v !== '' ? Number(v) : null)} />
            </div>
            <SaveButton saving={saving} onClick={() => saveSection('academic', profile.academic)} />
          </div>
        )}

        {activeTab === 'Previous Education' && (
          <div className="space-y-6">
            <div>
              <h3 className="font-semibold mb-3">10th Standard</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <Field
                  label="School Name"
                  value={profile.previous_education?.tenth?.school_name}
                  onChange={(v) =>
                    updateField('previous_education', 'tenth', { ...(profile.previous_education?.tenth || {}), school_name: v })
                  }
                />
                <Field
                  label="Board (CBSE/ICSE/State)"
                  value={profile.previous_education?.tenth?.board}
                  onChange={(v) =>
                    updateField('previous_education', 'tenth', { ...(profile.previous_education?.tenth || {}), board: v })
                  }
                />
                <Field
                  label="Passing Year"
                  type="number"
                  value={profile.previous_education?.tenth?.passing_year}
                  onChange={(v) =>
                    updateField('previous_education', 'tenth', { ...(profile.previous_education?.tenth || {}), passing_year: v ? Number(v) : null })
                  }
                />
                <Field
                  label="Percentage / CGPA"
                  value={profile.previous_education?.tenth?.percentage_or_cgpa}
                  onChange={(v) =>
                    updateField('previous_education', 'tenth', { ...(profile.previous_education?.tenth || {}), percentage_or_cgpa: v })
                  }
                />
              </div>
            </div>

            <div>
              <h3 className="font-semibold mb-3">12th / PUC / Diploma</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <Field
                  label="Institution Name"
                  value={profile.previous_education?.twelfth?.institution_name}
                  onChange={(v) =>
                    updateField('previous_education', 'twelfth', { ...(profile.previous_education?.twelfth || {}), institution_name: v })
                  }
                />
                <Field
                  label="Board"
                  value={profile.previous_education?.twelfth?.board}
                  onChange={(v) =>
                    updateField('previous_education', 'twelfth', { ...(profile.previous_education?.twelfth || {}), board: v })
                  }
                />
                <Field
                  label="Passing Year"
                  type="number"
                  value={profile.previous_education?.twelfth?.passing_year}
                  onChange={(v) =>
                    updateField('previous_education', 'twelfth', { ...(profile.previous_education?.twelfth || {}), passing_year: v ? Number(v) : null })
                  }
                />
                <Field
                  label="Percentage"
                  type="number"
                  step="0.01"
                  value={profile.previous_education?.twelfth?.percentage}
                  onChange={(v) =>
                    updateField('previous_education', 'twelfth', { ...(profile.previous_education?.twelfth || {}), percentage: v ? Number(v) : null })
                  }
                />
                <Field
                  label="Stream"
                  value={profile.previous_education?.twelfth?.stream}
                  onChange={(v) =>
                    updateField('previous_education', 'twelfth', { ...(profile.previous_education?.twelfth || {}), stream: v })
                  }
                />
              </div>
            </div>
            <SaveButton saving={saving} onClick={() => saveSection('previous_education', profile.previous_education)} />
          </div>
        )}

        {activeTab === 'Skills & Experience' && (
          <div className="space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <Field
                label="Technical Skills (comma-separated)"
                value={(profile.professional?.technical_skills || []).join(', ')}
                onChange={(v) => updateField('professional', 'technical_skills', v.split(',').map((s: string) => s.trim()).filter(Boolean))}
              />
              <Field
                label="Programming Languages (comma-separated)"
                value={(profile.professional?.programming_languages || []).join(', ')}
                onChange={(v) => updateField('professional', 'programming_languages', v.split(',').map((s: string) => s.trim()).filter(Boolean))}
              />
              <Field
                label="Frameworks (comma-separated)"
                value={(profile.professional?.frameworks || []).join(', ')}
                onChange={(v) => updateField('professional', 'frameworks', v.split(',').map((s: string) => s.trim()).filter(Boolean))}
              />
              <Field
                label="Databases & Tools (comma-separated)"
                value={(profile.professional?.databases || []).join(', ')}
                onChange={(v) => updateField('professional', 'databases', v.split(',').map((s: string) => s.trim()).filter(Boolean))}
              />
            </div>
            <SaveButton saving={saving} onClick={() => saveSection('professional', profile.professional)} />

            <hr className="border-slate-200 dark:border-slate-800" />

            {/* Projects */}
            <div>
              <h3 className="font-semibold mb-3">Projects</h3>
              <form onSubmit={addProject} className="grid grid-cols-1 md:grid-cols-4 gap-2 mb-4">
                <input
                  placeholder="Project Title"
                  value={newProj.title}
                  onChange={(e) => setNewProj({ ...newProj, title: e.target.value })}
                  className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
                />
                <input
                  placeholder="Tech Stack (e.g. React, FastAPI)"
                  value={newProj.tech_stack}
                  onChange={(e) => setNewProj({ ...newProj, tech_stack: e.target.value })}
                  className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
                />
                <input
                  placeholder="Short Description"
                  value={newProj.description}
                  onChange={(e) => setNewProj({ ...newProj, description: e.target.value })}
                  className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
                />
                <button type="submit" className="px-4 py-2 rounded-xl bg-indigo-600 text-white text-sm font-medium flex items-center justify-center gap-1">
                  <Plus className="w-4 h-4" /> Add Project
                </button>
              </form>
              <div className="space-y-2">
                {(profile.projects || []).map((p: any) => (
                  <div key={p.id} className="flex items-center justify-between p-3 rounded-xl border border-slate-200 dark:border-slate-800">
                    <div>
                      <div className="font-medium text-sm">{p.title}</div>
                      <div className="text-xs text-slate-500">{p.description} • {(p.tech_stack || []).join(', ')}</div>
                    </div>
                    <button onClick={() => deleteProject(p.id)} className="text-rose-500 p-1"><Trash2 className="w-4 h-4" /></button>
                  </div>
                ))}
              </div>
            </div>

            {/* Certifications */}
            <div>
              <h3 className="font-semibold mb-3">Certifications</h3>
              <form onSubmit={addCert} className="grid grid-cols-1 md:grid-cols-3 gap-2 mb-4">
                <input
                  placeholder="Certification Name"
                  value={newCert.name}
                  onChange={(e) => setNewCert({ ...newCert, name: e.target.value })}
                  className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
                />
                <input
                  placeholder="Issuer (e.g. AWS, Coursera)"
                  value={newCert.issuer}
                  onChange={(e) => setNewCert({ ...newCert, issuer: e.target.value })}
                  className="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
                />
                <button type="submit" className="px-4 py-2 rounded-xl bg-indigo-600 text-white text-sm font-medium flex items-center justify-center gap-1">
                  <Plus className="w-4 h-4" /> Add Certification
                </button>
              </form>
              <div className="space-y-2">
                {(profile.certifications || []).map((c: any) => (
                  <div key={c.id} className="flex items-center justify-between p-3 rounded-xl border border-slate-200 dark:border-slate-800">
                    <div className="text-sm font-medium">{c.name} <span className="text-slate-500 font-normal">— {c.issuer}</span></div>
                    <button onClick={() => deleteCert(c.id)} className="text-rose-500 p-1"><Trash2 className="w-4 h-4" /></button>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {activeTab === 'Online Profiles' && (
          <div className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <Field label="LinkedIn URL" value={profile.online_profiles?.linkedin_url} onChange={(v) => updateField('online_profiles', 'linkedin_url', v)} />
              <Field label="GitHub URL" value={profile.online_profiles?.github_url} onChange={(v) => updateField('online_profiles', 'github_url', v)} />
              <Field label="Portfolio URL" value={profile.online_profiles?.portfolio_url} onChange={(v) => updateField('online_profiles', 'portfolio_url', v)} />
              <Field label="LeetCode URL" value={profile.online_profiles?.leetcode_url} onChange={(v) => updateField('online_profiles', 'leetcode_url', v)} />
              <Field label="HackerRank URL" value={profile.online_profiles?.hackerrank_url} onChange={(v) => updateField('online_profiles', 'hackerrank_url', v)} />
            </div>
            <SaveButton saving={saving} onClick={() => saveSection('online_profiles', profile.online_profiles)} />
          </div>
        )}

        {activeTab === 'Preferences' && (
          <div className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <Field
                label="Preferred Job Roles (comma-separated)"
                value={(profile.preferences?.preferred_roles || []).join(', ')}
                onChange={(v) => updateField('preferences', 'preferred_roles', v.split(',').map((s: string) => s.trim()).filter(Boolean))}
              />
              <Field
                label="Preferred Locations (comma-separated)"
                value={(profile.preferences?.preferred_locations || []).join(', ')}
                onChange={(v) => updateField('preferences', 'preferred_locations', v.split(',').map((s: string) => s.trim()).filter(Boolean))}
              />
              <Field label="Availability" value={profile.preferences?.availability} onChange={(v) => updateField('preferences', 'availability', v)} />
              <Field label="Notice Period" value={profile.preferences?.notice_period} onChange={(v) => updateField('preferences', 'notice_period', v)} />
            </div>
            <SaveButton saving={saving} onClick={() => saveSection('preferences', profile.preferences)} />
          </div>
        )}

        {activeTab === 'Preview' && (
          <div className="space-y-6">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 text-indigo-600 font-semibold text-base">
                <Eye className="w-5 h-5" /> Complete Profile Summary
              </div>
              <span className="text-xs font-semibold px-3 py-1 rounded-full bg-indigo-50 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300">
                {profile.completion?.completion_percentage ?? 0}% Complete
              </span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <SummaryCard title="Personal Information">
                <SummaryRow label="Full Name" value={profile.personal?.full_name} />
                <SummaryRow label="Email" value={profile.personal?.email} />
                <SummaryRow label="Mobile" value={profile.personal?.primary_mobile} />
                <SummaryRow label="Date of Birth" value={profile.personal?.date_of_birth} />
                <SummaryRow label="City / State" value={[profile.personal?.city, profile.personal?.state].filter(Boolean).join(', ')} />
                <SummaryRow label="Current Address" value={profile.personal?.current_address} />
              </SummaryCard>

              <SummaryCard title="Academic Information">
                <SummaryRow label="USN / ID" value={profile.academic?.usn} />
                <SummaryRow label="College" value={profile.academic?.college_name} />
                <SummaryRow label="Degree & Branch" value={[profile.academic?.degree, profile.academic?.branch].filter(Boolean).join(' • ')} />
                <SummaryRow label="Graduation Year" value={profile.academic?.graduation_year} />
                <SummaryRow label="CGPA" value={profile.academic?.cgpa} />
                <SummaryRow label="Active Backlogs" value={profile.academic?.active_backlogs} />
              </SummaryCard>

              <SummaryCard title="Previous Education">
                <SummaryRow
                  label="10th Standard"
                  value={
                    profile.previous_education?.tenth?.percentage_or_cgpa
                      ? `${profile.previous_education.tenth.percentage_or_cgpa}% (${profile.previous_education.tenth.board || 'Board'})`
                      : null
                  }
                />
                <SummaryRow
                  label="12th / PU / Diploma"
                  value={
                    profile.previous_education?.twelfth?.percentage
                      ? `${profile.previous_education.twelfth.percentage}% (${profile.previous_education.twelfth.board || 'Board'})`
                      : null
                  }
                />
              </SummaryCard>

              <SummaryCard title="Online Profiles & Preferences">
                <SummaryRow label="LinkedIn" value={profile.online_profiles?.linkedin_url} />
                <SummaryRow label="GitHub" value={profile.online_profiles?.github_url} />
                <SummaryRow label="Portfolio" value={profile.online_profiles?.portfolio_url} />
                <SummaryRow label="Preferred Roles" value={(profile.preferences?.preferred_roles || []).join(', ')} />
                <SummaryRow label="Preferred Locations" value={(profile.preferences?.preferred_locations || []).join(', ')} />
              </SummaryCard>
            </div>

            <SummaryCard title="Technical Skills">
              {(profile.professional?.technical_skills || []).length > 0 ? (
                <div className="flex flex-wrap gap-2">
                  {profile.professional.technical_skills.map((s: string) => (
                    <span
                      key={s}
                      className="px-2.5 py-1 rounded-full text-xs font-medium bg-indigo-50 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300"
                    >
                      {s}
                    </span>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-slate-500">No skills added yet.</p>
              )}
            </SummaryCard>

            {(profile.projects || []).length > 0 && (
              <SummaryCard title="Projects">
                <div className="space-y-2">
                  {profile.projects.map((p: any) => (
                    <div key={p.id} className="text-sm">
                      <span className="font-semibold">{p.title}</span>
                      {p.description && <span className="text-slate-500"> — {p.description}</span>}
                    </div>
                  ))}
                </div>
              </SummaryCard>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

function Field({
  label,
  value,
  onChange,
  type = 'text',
  step,
}: {
  label: string;
  value: any;
  onChange: (val: string) => void;
  type?: string;
  step?: string;
}) {
  return (
    <div>
      <label className="block text-xs font-medium text-slate-600 dark:text-slate-400 mb-1">{label}</label>
      <input
        type={type}
        step={step}
        value={value ?? ''}
        onChange={(e) => onChange(e.target.value)}
        className="w-full px-3.5 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
      />
    </div>
  );
}

function SaveButton({ saving, onClick }: { saving: boolean; onClick: () => void }) {
  return (
    <button
      type="button"
      disabled={saving}
      onClick={onClick}
      className="px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-semibold flex items-center gap-2 disabled:opacity-60"
    >
      <Save className="w-4 h-4" /> {saving ? 'Saving...' : 'Save Changes'}
    </button>
  );
}

function SummaryCard({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-950/50 space-y-2">
      <h3 className="text-sm font-semibold text-slate-800 dark:text-slate-100">{title}</h3>
      <div className="space-y-1.5">{children}</div>
    </div>
  );
}

function SummaryRow({ label, value }: { label: string; value: any }) {
  const display = value !== null && value !== undefined && String(value).trim() !== '' ? String(value) : 'Not added';
  return (
    <div className="flex justify-between gap-3 text-xs">
      <span className="text-slate-500 dark:text-slate-400">{label}</span>
      <span className={`font-medium text-right ${display === 'Not added' ? 'text-slate-400 italic' : 'text-slate-800 dark:text-slate-200'}`}>
        {display}
      </span>
    </div>
  );
}
