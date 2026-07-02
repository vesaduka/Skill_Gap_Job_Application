import { useCallback, useEffect, useState } from 'react'
import {
  Navigate,
  NavLink,
  Route,
  Routes,
  useLocation,
  useNavigate,
  useParams,
} from 'react-router-dom'
import {
  Bar,
  BarChart,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  BriefcaseBusiness,
  ClipboardList,
  Eye,
  EyeOff,
  FileDown,
  FileUp,
  LayoutDashboard,
  LogOut,
  Plus,
  Save,
  Trash2,
  UserRound,
  UserPlus,
} from 'lucide-react'
import './App.css'
import { apiClient } from './api/client'
import { AuthProvider } from './context/AuthContext'
import { useAuth } from './context/useAuth'

const statusColors = {
  PENDING: '#64748b',
  REVIEWING: '#2563eb',
  INTERVIEW: '#7c3aed',
  REJECTED: '#dc2626',
  ACCEPTED: '#15803d',
}

function App() {
  return (
    <AuthProvider>
      <Routes>
        <Route path="/" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route
          path="/candidate/dashboard"
          element={<Protected role="CANDIDATE"><CandidateDashboard /></Protected>}
        />
        <Route
          path="/candidate/jobs"
          element={<Protected role="CANDIDATE"><CandidateJobs /></Protected>}
        />
        <Route
          path="/candidate/jobs/:id"
          element={<Protected role="CANDIDATE"><CandidateJobDetail /></Protected>}
        />
        <Route
          path="/candidate/applications"
          element={<Protected role="CANDIDATE"><CandidateApplications /></Protected>}
        />
        <Route
          path="/candidate/profile"
          element={<Protected role="CANDIDATE"><ProfilePage /></Protected>}
        />
        <Route
          path="/recruiter/dashboard"
          element={<Protected role="RECRUITER"><RecruiterDashboard /></Protected>}
        />
        <Route
          path="/recruiter/jobs"
          element={<Protected role="RECRUITER"><RecruiterJobs /></Protected>}
        />
        <Route
          path="/recruiter/jobs/:id"
          element={<Protected role="RECRUITER"><RecruiterJobDetail /></Protected>}
        />
        <Route
          path="/recruiter/jobs/:id/applicants"
          element={<Protected role="RECRUITER"><ApplicantList /></Protected>}
        />
        <Route
          path="/recruiter/applications"
          element={<Protected role="RECRUITER"><RecruiterApplications /></Protected>}
        />
        <Route
          path="/recruiter/profile"
          element={<Protected role="RECRUITER"><ProfilePage /></Protected>}
        />
      </Routes>
    </AuthProvider>
  )
}

function Protected({ children, role }) {
  const { token, role: userRole } = useAuth()
  if (!token) return <Navigate to="/" replace />
  if (role && userRole !== role) {
    return <Navigate to={userRole === 'RECRUITER' ? '/recruiter/dashboard' : '/candidate/dashboard'} replace />
  }
  return children
}

function Shell({ children }) {
  const { role, logout } = useAuth()
  const primaryLinks = role === 'RECRUITER'
    ? [
        ['Dashboard', '/recruiter/dashboard', LayoutDashboard],
        ['Job Listings', '/recruiter/jobs', BriefcaseBusiness],
        ['Applications', '/recruiter/applications', ClipboardList],
      ]
    : [
        ['Dashboard', '/candidate/dashboard', LayoutDashboard],
        ['Jobs', '/candidate/jobs', BriefcaseBusiness],
        ['Applications', '/candidate/applications', ClipboardList],
      ]
  const settingsLinks = role === 'RECRUITER'
    ? [['Profile', '/recruiter/profile', UserRound]]
    : [['Profile', '/candidate/profile', UserRound]]
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand"><BriefcaseBusiness size={22} /> Skill Gap Jobs</div>
        <div className="role-badge">{role === 'RECRUITER' ? 'Recruiter' : 'Candidate'}</div>
        <nav className="nav-section">
          <span className="nav-label">Workspace</span>
          {primaryLinks.map(([label, to, Icon]) => <NavLink className="nav-link" key={to} to={to}><Icon size={17} /> {label}</NavLink>)}
        </nav>
        <nav className="nav-section">
          <span className="nav-label">Settings</span>
          {settingsLinks.map(([label, to, Icon]) => <NavLink className="nav-link" key={to} to={to}><Icon size={17} /> {label}</NavLink>)}
        </nav>
        <button className="ghost icon-text" type="button" onClick={logout}><LogOut size={18} /> Sign out</button>
      </aside>
      <main className="workspace">{children}</main>
    </div>
  )
}

function Login() {
  const { login } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()
  const [form, setForm] = useState({ email: '', password: '' })
  const [resetForm, setResetForm] = useState({ email: '', new_password: '' })
  const [showReset, setShowReset] = useState(false)
  const [message, setMessage] = useState(location.state?.message || '')

  async function submit(event) {
    event.preventDefault()
    setMessage('')
    try {
      const userRole = await login(form.email, form.password)
      navigate(userRole === 'RECRUITER' ? '/recruiter/dashboard' : '/candidate/dashboard')
    } catch (error) {
      setMessage(errorMessage(error))
    }
  }

  async function resetPassword(event) {
    event.preventDefault()
    setMessage('')
    try {
      const { data } = await apiClient.post('/api/auth/forgot-password', resetForm)
      setMessage(data?.message || 'Password changed successfully')
      setForm({ email: resetForm.email, password: '' })
      setResetForm({ email: '', new_password: '' })
      setShowReset(false)
    } catch (error) {
      setMessage(errorMessage(error))
    }
  }

  return (
    <main className="auth-page">
      <div className="auth-layout">
        <AuthVisual />
        <section className="auth-panel">
          <div className="auth-heading">
            <span className="auth-kicker">Job matching platform</span>
            <h1>Welcome back</h1>
            <p>Continue tracking roles, matches, skill gaps, and applications.</p>
          </div>
          <form onSubmit={submit} className="stack">
            <label>Email<input type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></label>
            <label>Password<PasswordInput value={form.password} onChange={(value) => setForm({ ...form, password: value })} /></label>
            {message && <p className={message.includes('successful') ? 'success' : 'error'}>{message}</p>}
            <button className="primary" type="submit">Sign in</button>
          </form>
          <div className="auth-links">
            <button className="link-button" type="button" onClick={() => setShowReset(!showReset)}>Forgot password?</button>
            <button className="link-button icon-text" type="button" onClick={() => navigate('/register')}><UserPlus size={18} /> Create account</button>
          </div>
          {showReset && (
            <form onSubmit={resetPassword} className="stack reset-form">
              <label>Email<input type="email" value={resetForm.email} onChange={(e) => setResetForm({ ...resetForm, email: e.target.value })} /></label>
              <label>New password<PasswordInput value={resetForm.new_password} onChange={(value) => setResetForm({ ...resetForm, new_password: value })} /></label>
              <button className="primary" type="submit">Change password</button>
            </form>
          )}
        </section>
      </div>
    </main>
  )
}

function Register() {
  const navigate = useNavigate()
  const [role, setRole] = useState('CANDIDATE')
  const [form, setForm] = useState({ email: '', password: '', first_name: '', last_name: '', company_name: '' })
  const [message, setMessage] = useState('')
  const [fieldErrors, setFieldErrors] = useState({})

  async function submit(event) {
    event.preventDefault()
    setMessage('')
    const validationErrors = validateRegistrationFields(form)
    setFieldErrors(validationErrors)
    if (Object.keys(validationErrors).length > 0) return

    try {
      const { data } = await apiClient.post('/api/auth/register', { ...form, role })
      const successMessage = data?.message || 'Registration successful'
      setMessage(`${successMessage}. Redirecting to sign in...`)
      window.setTimeout(() => {
        navigate('/', {
          replace: true,
          state: { message: `${successMessage}. Please sign in.` },
        })
      }, 1200)
    } catch (error) {
      const apiErrors = fieldErrorsFromApi(error)
      setFieldErrors(apiErrors)
      setMessage(Object.keys(apiErrors).length ? '' : errorMessage(error))
    }
  }

  function updateField(name, value) {
    setForm({ ...form, [name]: value })
    setFieldErrors(({ [name]: _removed, ...rest }) => rest)
  }

  return (
    <main className="auth-page">
      <div className="auth-layout">
        <AuthVisual />
        <section className="auth-panel wide">
          <div className="auth-heading">
            <span className="auth-kicker">Start with the right role</span>
            <h1>Create account</h1>
            <p>Build a profile for job matching, CV analysis, and application tracking.</p>
          </div>
          <div className="segmented">
            <button className={role === 'CANDIDATE' ? 'active' : ''} type="button" onClick={() => setRole('CANDIDATE')}>Candidate</button>
            <button className={role === 'RECRUITER' ? 'active' : ''} type="button" onClick={() => setRole('RECRUITER')}>Recruiter</button>
          </div>
          <form onSubmit={submit} className="stack">
            <label>
              Email
              <input type="email" value={form.email} onChange={(e) => updateField('email', e.target.value)} />
              {fieldErrors.email && <span className="field-error">{fieldErrors.email}</span>}
            </label>
            <label>
              Password
              <PasswordInput value={form.password} onChange={(value) => updateField('password', value)} />
              {fieldErrors.password && <span className="field-error">{fieldErrors.password}</span>}
            </label>
            {role === 'CANDIDATE' ? (
              <div className="two-col">
                <label>First name<input value={form.first_name} onChange={(e) => updateField('first_name', e.target.value)} /></label>
                <label>Last name<input value={form.last_name} onChange={(e) => updateField('last_name', e.target.value)} /></label>
              </div>
            ) : (
              <label>Company<input value={form.company_name} onChange={(e) => updateField('company_name', e.target.value)} /></label>
            )}
            {message && <p className={message.includes('successful') ? 'success' : 'error'}>{message}</p>}
            <button className="primary icon-text" type="submit"><Save size={18} /> Register</button>
          </form>
          <div className="auth-links single">
            <button className="link-button" type="button" onClick={() => navigate('/')}>Already have an account? Sign in</button>
          </div>
        </section>
      </div>
    </main>
  )
}

function AuthVisual() {
  return (
    <section className="auth-visual" aria-hidden="true">
      <div className="auth-brand-mark">
        <span><BriefcaseBusiness size={20} /></span>
        <strong>Skill Gap Jobs</strong>
      </div>
      <div className="auth-story">
        <h2>Skill-aware matching for better applications.</h2>
        <p>Compare CV signals with job requirements, reveal missing skills, and turn every application into a clearer next step.</p>
      </div>
      <div className="auth-network">
        <div className="network-row">
          <div className="network-node">CV</div>
          <span className="network-line" />
          <div className="network-node primary-node">Match</div>
          <span className="network-line" />
          <div className="network-node">Job</div>
        </div>
        <div className="network-row secondary-row">
          <div className="network-pill">Skill gap</div>
          <span className="network-line short-line" />
          <div className="network-pill">Course path</div>
        </div>
      </div>
      <div className="auth-insight-card">
        <div className="insight-row">
          <div className="talent-avatar"><UserRound size={24} /></div>
          <div>
            <strong>Candidate profile</strong>
            <span>Semantic match preview</span>
          </div>
          <b>Fit</b>
        </div>
        <div className="insight-meter"><span /></div>
        <div className="insight-tags">
          <span>CV analysis</span>
          <span>Skill gap</span>
          <span>Course path</span>
        </div>
      </div>
    </section>
  )
}

function PasswordInput({ value, onChange }) {
  const [visible, setVisible] = useState(false)
  return (
    <div className="password-field">
      <input type={visible ? 'text' : 'password'} value={value} onChange={(e) => onChange(e.target.value)} />
      <button type="button" className="password-toggle" onClick={() => setVisible(!visible)} aria-label={visible ? 'Hide password' : 'Show password'}>
        {visible ? <EyeOff size={18} /> : <Eye size={18} />}
      </button>
    </div>
  )
}

function CandidateDashboard() {
  const { authHeader, setCurrentResumeId } = useAuth()
  const [skills, setSkills] = useState([])
  const [message, setMessage] = useState('')
  const { data: applications } = useApi('/api/applications/me')
  const { data: jobs } = useApi('/api/jobs')
  const { data: currentResume, refresh: refreshResume } = useApi('/api/resumes/current')
  const stats = applicationStats(applications || [])
  const appliedJobIds = new Set((applications || []).map((application) => application.job_id))
  const recommendedJobs = (jobs || [])
    .filter((job) => !appliedJobIds.has(job.job_id))
    .slice(0, 4)
  const recentApplications = (applications || []).slice(0, 5)
  const profileSkills = skills.slice(0, 10)
  const candidateAction = candidateNextAction(currentResume, recommendedJobs.length, recentApplications.length)

  useEffect(() => {
    setCurrentResumeId(currentResume?.resume_id || '')
    setSkills(currentResume?.parsed_skills || [])
  }, [currentResume, setCurrentResumeId])

  async function upload(event) {
    const file = event.target.files?.[0]
    if (!file) return
    setMessage('')
    const body = new FormData()
    body.append('file', file)
    try {
      const { data } = await apiClient.post('/api/resumes/upload', body, { headers: authHeader() })
      setCurrentResumeId(data.resume_id)
      setSkills(data.parsed_skills)
      setMessage('CV processed successfully.')
      refreshResume()
    } catch (error) {
      setMessage(errorMessage(error))
    } finally {
      event.target.value = ''
    }
  }

  async function exportCv() {
    if (!currentResume?.download_url) return
    setMessage('')
    try {
      const { data } = await apiClient.get(currentResume.download_url, {
        headers: authHeader(),
        responseType: 'blob',
      })
      const url = URL.createObjectURL(data)
      const link = document.createElement('a')
      link.href = url
      link.download = currentResume.file_name || 'cv.pdf'
      link.click()
      URL.revokeObjectURL(url)
    } catch (error) {
      setMessage(errorMessage(error))
    }
  }

  async function deleteCv() {
    setMessage('')
    try {
      await apiClient.delete('/api/resumes/current', { headers: authHeader() })
      setCurrentResumeId('')
      setSkills([])
      setMessage('CV deleted. You can upload another CV now.')
      refreshResume()
    } catch (error) {
      setMessage(errorMessage(error))
    }
  }

  return (
    <Shell>
      <Header title="Candidate Dashboard" />
      <section className="grid metrics">
        <Metric label="Applications" value={stats.total} />
        <Metric label="Interviews" value={stats.interviews} />
        <Metric label="Rejected" value={stats.rejected} />
        <Metric label="Success rate" value={`${stats.successRate}%`} />
        <Metric label="Accepted" value={stats.accepted} />
      </section>
      <section className="dashboard-grid">
        <div className="panel action-panel">
          <h2>Suggested Next Action</h2>
          <strong>{candidateAction.title}</strong>
          <p className="muted">{candidateAction.text}</p>
        </div>
        <div className="panel action-panel">
          <h2>CV Skill Highlights</h2>
          {profileSkills.length ? <SkillList skills={profileSkills} /> : <EmptyState title="No CV skills yet" text="Upload a PDF CV to extract skills and unlock recommendations." />}
        </div>
      </section>
      <section className="panel">
        <div className="section-title"><h2>Upload CV</h2><FileUp size={20} /></div>
        {currentResume ? (
          <div className="current-cv">
            <div>
              <strong>{currentResume.file_name}</strong>
              <span className="muted">Uploaded {formatDate(currentResume.uploaded_at)}</span>
            </div>
            <div className="actions">
              <button className="ghost small icon-text" type="button" onClick={exportCv}><FileDown size={16} /> Export PDF</button>
              <button className="ghost small icon-text" type="button" onClick={deleteCv}><Trash2 size={16} /> Delete</button>
            </div>
          </div>
        ) : (
          <input type="file" accept="application/pdf" onChange={upload} />
        )}
        {message && <p className={isSuccessMessage(message) ? 'success' : 'error'}>{message}</p>}
        {skills.length > 0 && <SkillList skills={skills} />}
      </section>
      <section className="candidate-dashboard-grid">
        <div className="panel chart-panel compact-chart">
          <h2>Application Status</h2>
          <StatusChart applications={applications || []} />
        </div>
        <div className="panel">
          <h2>Recommended Jobs</h2>
          {recommendedJobs.length ? (
            <div className="compact-list">
              {recommendedJobs.map((job) => (
                <NavLink className="compact-row" key={job.job_id} to={`/candidate/jobs/${job.job_id}`}>
                  <span>{job.title}<small>{job.company}</small></span>
                  <strong>View</strong>
                </NavLink>
              ))}
            </div>
          ) : (
            <EmptyState title="No new jobs to show" text="New open jobs will appear here once they are available." />
          )}
        </div>
        <div className="panel">
          <h2>Recent Applications</h2>
          {recentApplications.length ? (
            <div className="compact-list">
              {recentApplications.map((application) => (
                <div className="compact-row" key={application.application_id}>
                  <span>{application.job_title}<small>{application.company}</small></span>
                  <strong>{application.status}</strong>
                </div>
              ))}
            </div>
          ) : (
            <EmptyState title="No applications yet" text="Jobs you apply to will appear here with their current status." />
          )}
        </div>
      </section>
    </Shell>
  )
}

function CandidateJobs() {
  const { data: jobs, loading, error } = useApi('/api/jobs')
  const [search, setSearch] = useState('')
  const [workMode, setWorkMode] = useState('')
  const [positionType, setPositionType] = useState('')
  const filteredJobs = (jobs || []).filter((job) => {
    const text = `${job.title} ${job.company}`.toLowerCase()
    return text.includes(search.trim().toLowerCase())
      && (!workMode || job.work_mode === workMode)
      && (!positionType || job.position_type === positionType)
  })
  return (
    <Shell>
      <Header title="Open Jobs" />
      <Message loading={loading} error={error} />
      <section className="panel filter-bar">
        <label>Search<input value={search} placeholder="Search by job name" onChange={(e) => setSearch(e.target.value)} /></label>
        <label>Work mode<select value={workMode} onChange={(e) => setWorkMode(e.target.value)}>
          <option value="">All</option>
          <option value="REMOTE">Remote</option>
          <option value="HYBRID">Hybrid</option>
          <option value="ON_SITE">On-site</option>
        </select></label>
        <label>Position<select value={positionType} onChange={(e) => setPositionType(e.target.value)}>
          <option value="">All</option>
          <option value="INTERNSHIP">Internship</option>
          <option value="FULL_TIME">Full-time job</option>
          <option value="PART_TIME">Part-time job</option>
        </select></label>
      </section>
      <div className="list-grid">
        {filteredJobs.map((job) => (
          <article className="item-card" key={job.job_id}>
            <h2>{job.title}</h2>
            <p>{job.company}</p>
            <p className="muted">{job.location || 'Location not specified'} · {job.deadline || 'No deadline'}</p>
            <p className="muted">{formatEnum(job.work_mode) || 'Work mode not specified'} · {formatEnum(job.position_type) || 'Position not specified'}</p>
            <NavLink className="primary small" to={`/candidate/jobs/${job.job_id}`}>View</NavLink>
          </article>
        ))}
      </div>
      {!loading && filteredJobs.length === 0 && <p className="muted">No jobs match your filters.</p>}
    </Shell>
  )
}

function CandidateJobDetail() {
  const { id } = useParams()
  const { authHeader, currentResumeId } = useAuth()
  const { data: job } = useApi(`/api/jobs/${id}`)
  const { data: applications } = useApi('/api/applications/me')
  const [match, setMatch] = useState(null)
  const [matchError, setMatchError] = useState('')
  const [loadingMatch, setLoadingMatch] = useState(false)
  const [courses, setCourses] = useState({})
  const [message, setMessage] = useState('')
  const [submitted, setSubmitted] = useState(false)
  const expired = isExpired(job?.deadline)
  const alreadyApplied = submitted || (applications || []).some((application) => application.job_id === id)
  const canApply = Boolean(match && job?.status === 'OPEN' && !expired && !alreadyApplied)

  async function viewMatch() {
    setMessage('')
    setMatchError('')
    setLoadingMatch(true)
    try {
      const { data } = await apiClient.get(`/api/jobs/${id}/match-score`, { headers: authHeader() })
      setMatch(data)
    } catch (error) {
      setMatch(null)
      setCourses({})
      setMatchError(errorMessage(error))
    } finally {
      setLoadingMatch(false)
    }
  }

  useEffect(() => {
    async function loadCourses() {
      if (!match?.skill_gaps) return
      const results = {}
      for (const skill of match.skill_gaps) {
        const { data } = await apiClient.get(`/api/skills/${encodeURIComponent(skill)}/courses`, { headers: authHeader() })
        results[skill] = data
      }
      setCourses(results)
    }
    loadCourses().catch(() => setCourses({}))
  }, [match, authHeader])

  async function apply() {
    setMessage('')
    try {
      await apiClient.post('/api/applications', { job_id: id, resume_id: currentResumeId || null }, { headers: authHeader() })
      setSubmitted(true)
      setMessage('Application submitted.')
    } catch (error) {
      const detail = errorMessage(error)
      if (detail.toLowerCase().includes('already') || error?.response?.status === 409) {
        setSubmitted(true)
        setMessage('You have already applied for this job.')
      } else {
        setMessage(detail)
      }
    }
  }

  return (
    <Shell>
      <Header title={job?.title || 'Job Detail'} />
      {job && <section className="panel"><h2>{job.company}</h2><p className="muted">{job.location || 'Location not specified'} · {job.deadline || 'No deadline'}</p><p>{job.description}</p><SkillList skills={job.required_skills} /></section>}
      <section className="panel match-panel">
        <div className="match-panel-header">
          <div className="match-copy"><h2>Match Score</h2>{matchError && <p className="error">{matchError}</p>}</div>
          {match && (
            <div className="score-grid">
              <ScoreBlock label="Overall" value={match.match_score} />
              <ScoreBlock label="Skill Match" value={match.skill_match_score} />
            </div>
          )}
        </div>
        {!match && !matchError && <p className="muted match-help">View the match score when you are ready to evaluate this job.</p>}
        {expired && <p className="error">The application deadline has passed.</p>}
        {match && <div className="match-gaps"><SkillList title="Skill Gaps" skills={match.skill_gaps} /></div>}
        <div className="match-panel-footer">
          {(alreadyApplied && !message) && <p className="success">You have already applied for this job.</p>}
          {message && <p className={message.includes('submitted') || message.includes('already applied') ? 'success' : 'error'}>{message}</p>}
          <div className="button-row">
          {!match && <button className="primary" type="button" disabled={loadingMatch} onClick={viewMatch}>{loadingMatch ? 'Calculating...' : 'View match'}</button>}
          {!alreadyApplied && <button className="primary" type="button" disabled={!canApply} onClick={apply}>Apply</button>}
          </div>
        </div>
      </section>
      {Object.keys(courses).length > 0 && (
        <section className="course-section">
          <Header title="Recommended Courses" />
          <div className="list-grid">
            {Object.entries(courses).map(([skill, items]) => {
              const course = items[0]
              if (!course) return null
              return (
                <a className="item-card" key={`${skill}-${course.url}`} href={course.url} target="_blank">
                  <h2>{skill}</h2>
                  <p>{course.title}</p>
                  <p className="muted">{course.platform}</p>
                </a>
              )
            })}
          </div>
        </section>
      )}
    </Shell>
  )
}

function CandidateApplications() {
  const { data, loading, error } = useApi('/api/applications/me')
  return (
    <Shell>
      <Header title="Applications" />
      <Message loading={loading} error={error} />
      <DataTable rows={data || []} columns={['job_title', 'company', 'status', 'match_score_at_apply', 'application_date']} />
    </Shell>
  )
}

function RecruiterDashboard() {
  const { authHeader } = useAuth()
  const { data: jobs } = useApi('/api/jobs/mine')
  const [owned, setOwned] = useState([])

  useEffect(() => {
    async function load() {
      const rows = []
      const activeJobs = (jobs || []).filter(isActiveRecruiterJob)
      for (const job of activeJobs) {
        try {
          const { data } = await apiClient.get(`/api/jobs/${job.job_id}/applicants`, { headers: authHeader() })
          rows.push({
            ...job,
            applicants: data.map((applicant) => ({
              ...applicant,
              job_title: job.title,
            })),
          })
        } catch {
          // Open jobs from other recruiters are hidden from this dashboard.
        }
      }
      setOwned(rows)
    }
    load()
  }, [jobs, authHeader])

  const bars = owned.map((job) => ({ name: job.title, applications: job.applicants.length }))
  const applicants = owned.flatMap((job) => job.applicants)
  const pendingApplicants = applicants.filter((applicant) => ['PENDING', 'REVIEWING'].includes(applicant.application_status))
  const recentApplicants = applicants.slice(0, 5)
  const topJobs = [...owned]
    .sort((a, b) => b.applicants.length - a.applicants.length)
    .slice(0, 4)
  const statuses = Object.entries(countStatuses(applicants)).map(([name, value]) => ({ name, value }))
  const openJobs = (jobs || []).filter(isActiveRecruiterJob).length
  const avgMatch = applicants.length
    ? Math.round(applicants.reduce((sum, applicant) => sum + Number(applicant.match_score || 0), 0) / applicants.length)
    : 0
  const nextAction = recruiterNextAction(openJobs, applicants.length, pendingApplicants.length)

  return (
    <Shell>
      <Header title="Recruiter Dashboard" />
      <section className="grid metrics">
        <Metric label="Open jobs" value={openJobs} />
        <Metric label="Applications" value={applicants.length} />
        <Metric label="Avg. match" value={`${avgMatch}%`} />
        <Metric label="Needs review" value={pendingApplicants.length} />
      </section>
      <section className="dashboard-grid">
        <div className="panel action-panel">
          <h2>Suggested Next Action</h2>
          <strong>{nextAction.title}</strong>
          <p className="muted">{nextAction.text}</p>
        </div>
        <div className="panel action-panel">
          <h2>Top Jobs</h2>
          {topJobs.some((job) => job.applicants.length > 0) ? (
            <div className="compact-list">
              {topJobs.map((job) => (
                <div className="compact-row" key={job.job_id}>
                  <span>{job.title}</span>
                  <strong>{job.applicants.length}</strong>
                </div>
              ))}
            </div>
          ) : (
            <EmptyState title="No applicant ranking yet" text="Jobs with applicants will be ranked here." />
          )}
        </div>
      </section>
      <section className="dashboard-grid">
        <div className="panel chart-panel compact-chart">
          <h2>Applications Per Listing</h2>
          {applicants.length ? <SimpleBar data={bars} /> : <EmptyState title="No applications yet" text="Applications will appear here after candidates apply to your open jobs." />}
        </div>
        <div className="panel chart-panel compact-chart">
          <h2>Status Distribution</h2>
          {statuses.length ? <SimplePie data={statuses} /> : <EmptyState title="No statuses yet" text="Candidate statuses will populate once applications are reviewed." />}
        </div>
      </section>
      <section className="dashboard-grid applicant-summary-grid">
        <div className="panel">
          <h2>Applicants Needing Review</h2>
          {pendingApplicants.length ? (
            <ApplicantSummaryList rows={pendingApplicants.slice(0, 5)} />
          ) : (
            <EmptyState title="Review queue is clear" text="Pending and reviewing applicants will appear here." />
          )}
        </div>
        <div className="panel">
          <h2>Recent Applicants</h2>
          {recentApplicants.length ? (
            <ApplicantSummaryList rows={recentApplicants} />
          ) : (
            <EmptyState title="No recent applicants" text="Recent candidate activity will appear here." />
          )}
        </div>
      </section>
    </Shell>
  )
}

function ProfilePage() {
  return (
    <Shell>
      <Header title="Profile" />
      <ProfilePanel />
    </Shell>
  )
}

function RecruiterJobs() {
  const { authHeader } = useAuth()
  const { data: jobs, refresh } = useApi('/api/jobs/mine')
  const [form, setForm] = useState({ title: '', description: '', location: '', work_mode: 'REMOTE', position_type: 'FULL_TIME', required_skills: '', deadline: '' })
  const [message, setMessage] = useState('')
  const [creating, setCreating] = useState(false)
  const [hasDeadline, setHasDeadline] = useState(false)
  const [showCreateForm, setShowCreateForm] = useState(false)

  async function create(event) {
    event.preventDefault()
    if (creating) return
    setMessage('')
    setCreating(true)
    try {
      await apiClient.post('/api/jobs', {
        title: form.title,
        description: form.description,
        location: form.location || null,
        work_mode: form.work_mode,
        position_type: form.position_type,
        required_skills: splitSkills(form.required_skills),
        deadline: hasDeadline ? form.deadline || null : null,
      }, { headers: authHeader() })
      setForm({ title: '', description: '', location: '', work_mode: 'REMOTE', position_type: 'FULL_TIME', required_skills: '', deadline: '' })
      setHasDeadline(false)
      setMessage('Job created.')
      setShowCreateForm(false)
      refresh()
    } catch (error) {
      setMessage(errorMessage(error))
    } finally {
      setCreating(false)
    }
  }

  return (
    <Shell>
      <Header title="Job Listings" />
      <div className="actions page-actions">
        <button className="primary icon-text" type="button" onClick={() => setShowCreateForm(!showCreateForm)}><Plus size={18} /> Create Job Listing</button>
      </div>
      {showCreateForm && <section className="panel form-panel">
        <form className="stack" onSubmit={create}>
          <label>Title<input value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></label>
          <label>Description<textarea value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></label>
          <label>Location<input value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} /></label>
          <div className="two-col">
            <label>Work mode<select value={form.work_mode} onChange={(e) => setForm({ ...form, work_mode: e.target.value })}>
              <option value="REMOTE">Remote</option>
              <option value="HYBRID">Hybrid</option>
              <option value="ON_SITE">On-site</option>
            </select></label>
            <label>Position<select value={form.position_type} onChange={(e) => setForm({ ...form, position_type: e.target.value })}>
              <option value="INTERNSHIP">Internship</option>
              <option value="FULL_TIME">Full-time job</option>
              <option value="PART_TIME">Part-time job</option>
            </select></label>
          </div>
          <label>Required skills<input value={form.required_skills} onChange={(e) => setForm({ ...form, required_skills: e.target.value })} /></label>
          <label className="check-row"><input type="checkbox" checked={!hasDeadline} onChange={(e) => setHasDeadline(!e.target.checked)} /> No deadline</label>
          {hasDeadline && <label>Deadline<input type="date" value={form.deadline} onChange={(e) => setForm({ ...form, deadline: e.target.value })} /></label>}
          {message && <p className={message.includes('created') ? 'success' : 'error'}>{message}</p>}
          <button className="primary icon-text" type="submit" disabled={creating}><Plus size={18} /> {creating ? 'Creating...' : 'Create job'}</button>
        </form>
      </section>}
      <div className="list-grid">
        {(jobs || []).map((job) => (
          <article className="item-card" key={job.job_id}>
            <h2>{job.title}</h2><p>{job.company}</p><p className="muted">{job.location || 'Location not specified'} · {job.deadline || 'No deadline'}</p>
            <p className="muted">{job.status}</p>
            <div className="actions">
              <NavLink className="primary small" to={`/recruiter/jobs/${job.job_id}`}>View</NavLink>
            </div>
          </article>
        ))}
      </div>
    </Shell>
  )
}

function RecruiterJobDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { authHeader } = useAuth()
  const { data: job, loading, error, refresh } = useApi(`/api/jobs/${id}`)
  const { data: applicants, refresh: refreshApplicants, error: applicantsError } = useApi(`/api/jobs/${id}/applicants`)
  const [message, setMessage] = useState('')
  const [editing, setEditing] = useState(false)
  const [form, setForm] = useState({
    title: '',
    description: '',
    location: '',
    work_mode: 'REMOTE',
    position_type: 'FULL_TIME',
    required_skills: '',
    deadline: '',
    status: 'OPEN',
  })

  useEffect(() => {
    if (!job) return
    setForm({
      title: job.title || '',
      description: job.description || '',
      location: job.location || '',
      work_mode: job.work_mode || 'REMOTE',
      position_type: job.position_type || 'FULL_TIME',
      required_skills: (job.required_skills || []).join(', '),
      deadline: job.deadline || '',
      status: job.status || 'OPEN',
    })
  }, [job])

  async function save(event) {
    event.preventDefault()
    setMessage('')
    try {
      await apiClient.patch(`/api/jobs/${id}`, {
        title: form.title,
        description: form.description,
        location: form.location || null,
        work_mode: form.work_mode,
        position_type: form.position_type,
        required_skills: splitSkills(form.required_skills),
        deadline: form.deadline || null,
        status: form.status,
      }, { headers: authHeader() })
      setMessage('Job updated.')
      setEditing(false)
      refresh()
    } catch (error) {
      setMessage(errorMessage(error))
    }
  }

  async function close() {
    setMessage('')
    try {
      await apiClient.patch(`/api/jobs/${id}`, { status: 'CLOSED' }, { headers: authHeader() })
      setMessage('Job closed.')
      refresh()
    } catch (error) {
      setMessage(errorMessage(error))
    }
  }

  async function remove() {
    setMessage('')
    try {
      await apiClient.delete(`/api/jobs/${id}`, { headers: authHeader() })
      navigate('/recruiter/jobs')
    } catch (error) {
      setMessage(errorMessage(error))
    }
  }

  async function updateStatus(applicationId, status) {
    await apiClient.patch(`/api/applications/${applicationId}/status`, { status }, { headers: authHeader() })
    refreshApplicants()
  }

  async function openCv(row) {
    const { data } = await apiClient.get(row.cv_url, {
      headers: authHeader(),
      responseType: 'blob',
    })
    const url = URL.createObjectURL(data)
    window.open(url, '_blank')
    setTimeout(() => URL.revokeObjectURL(url), 30000)
  }

  return (
    <Shell>
      <Header title={job?.title || 'Job Detail'} />
      <Message loading={loading} error={error} />
      {job && (
        <section className="panel">
          <div className="section-title">
            <div>
              <h2>{job.company}</h2>
              <p className="muted">{job.location || 'Location not specified'} · {job.deadline || 'No deadline'} · {job.status}</p>
            </div>
            <div className="actions">
              <button className="ghost small" type="button" onClick={() => setEditing(!editing)}>{editing ? 'Cancel' : 'Edit'}</button>
              <button className="ghost small" type="button" onClick={close}>Close</button>
              <button className="ghost small" type="button" onClick={remove}>Delete</button>
            </div>
          </div>
          {editing ? (
            <form className="stack profile-form" onSubmit={save}>
              <label>Title<input value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></label>
              <label>Description<textarea value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></label>
              <label>Location<input value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} /></label>
              <div className="two-col">
                <label>Work mode<select value={form.work_mode} onChange={(e) => setForm({ ...form, work_mode: e.target.value })}>
                  <option value="REMOTE">Remote</option>
                  <option value="HYBRID">Hybrid</option>
                  <option value="ON_SITE">On-site</option>
                </select></label>
                <label>Position<select value={form.position_type} onChange={(e) => setForm({ ...form, position_type: e.target.value })}>
                  <option value="INTERNSHIP">Internship</option>
                  <option value="FULL_TIME">Full-time job</option>
                  <option value="PART_TIME">Part-time job</option>
                </select></label>
              </div>
              <label>Required skills<input value={form.required_skills} onChange={(e) => setForm({ ...form, required_skills: e.target.value })} /></label>
              <div className="two-col">
                <label>Deadline<input type="date" value={form.deadline} onChange={(e) => setForm({ ...form, deadline: e.target.value })} /></label>
                <label>Status<select value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>
                  <option value="OPEN">Open</option>
                  <option value="CLOSED">Closed</option>
                  <option value="DRAFT">Draft</option>
                </select></label>
              </div>
              <button className="primary icon-text" type="submit"><Save size={18} /> Save changes</button>
            </form>
          ) : (
            <>
              <p>{job.description}</p>
              <SkillList skills={job.required_skills} />
            </>
          )}
          {message && <p className={isSuccessMessage(message) || message.includes('updated') || message.includes('closed') ? 'success' : 'error'}>{message}</p>}
        </section>
      )}
      {job && (
        <section className="panel">
          <div className="section-title">
            <h2>Applications</h2>
            <span className="muted">{(applicants || []).length} total</span>
          </div>
          {applicantsError && <p className="error">{applicantsError}</p>}
          {(applicants || []).length ? (
            <ApplicantTable rows={applicants || []} onOpenCv={openCv} onUpdateStatus={updateStatus} />
          ) : (
            <EmptyState title="No applications yet" text="Applicants for this job will appear here after candidates apply." />
          )}
        </section>
      )}
    </Shell>
  )
}

function RecruiterApplications() {
  const { authHeader } = useAuth()
  const { data: jobs, loading, error } = useApi('/api/jobs/mine')
  const [rows, setRows] = useState([])
  const [loadError, setLoadError] = useState('')

  const refreshApplications = useCallback(async () => {
    if (!jobs) return
    setLoadError('')
    try {
      const collected = []
      for (const job of jobs) {
        const { data } = await apiClient.get(`/api/jobs/${job.job_id}/applicants`, { headers: authHeader() })
        collected.push(...data.map((applicant) => ({
          ...applicant,
          job_title: job.title,
          job_status: job.status || 'OPEN',
        })))
      }
      setRows(collected)
    } catch (error) {
      setLoadError(errorMessage(error))
    }
  }, [authHeader, jobs])

  useEffect(() => {
    refreshApplications()
  }, [refreshApplications])

  async function updateStatus(applicationId, status) {
    await apiClient.patch(`/api/applications/${applicationId}/status`, { status }, { headers: authHeader() })
    refreshApplications()
  }

  async function openCv(row) {
    const { data } = await apiClient.get(row.cv_url, {
      headers: authHeader(),
      responseType: 'blob',
    })
    const url = URL.createObjectURL(data)
    window.open(url, '_blank')
    setTimeout(() => URL.revokeObjectURL(url), 30000)
  }

  const pending = rows.filter((row) => ['PENDING', 'REVIEWING'].includes(row.application_status)).length
  const average = rows.length
    ? Math.round(rows.reduce((sum, row) => sum + Number(row.match_score || 0), 0) / rows.length)
    : 0

  return (
    <Shell>
      <Header title="Applications" />
      <Message loading={loading} error={error || loadError} />
      <section className="grid metrics">
        <Metric label="Applications" value={rows.length} />
        <Metric label="Needs review" value={pending} />
        <Metric label="Avg. match" value={`${average}%`} />
      </section>
      <section className="panel">
        <div className="section-title">
          <h2>All Applications</h2>
          <span className="muted">{rows.length} total</span>
        </div>
        {rows.length ? (
          <ApplicantTable rows={rows} onOpenCv={openCv} onUpdateStatus={updateStatus} showJob />
        ) : (
          <EmptyState title="No applications yet" text="Applications across all your job listings will appear here." />
        )}
      </section>
    </Shell>
  )
}

function ApplicantList() {
  const { id } = useParams()
  const { authHeader } = useAuth()
  const { data, refresh, error } = useApi(`/api/jobs/${id}/applicants`)

  async function updateStatus(applicationId, status) {
    await apiClient.patch(`/api/applications/${applicationId}/status`, { status }, { headers: authHeader() })
    refresh()
  }

  async function openCv(row) {
    const { data } = await apiClient.get(row.cv_url, {
      headers: authHeader(),
      responseType: 'blob',
    })
    const url = URL.createObjectURL(data)
    window.open(url, '_blank')
    setTimeout(() => URL.revokeObjectURL(url), 30000)
  }

  return (
    <Shell>
      <Header title="Ranked Applicants" />
      {error && <p className="error">{error}</p>}
      <ApplicantTable rows={data || []} onOpenCv={openCv} onUpdateStatus={updateStatus} />
    </Shell>
  )
}

function ApplicantTable({ rows, onOpenCv, onUpdateStatus, showJob = false }) {
  return (
    <table>
      <thead><tr><th>Candidate</th>{showJob && <th>Job</th>}<th>Overall</th><th>Skill Match</th><th>Gaps</th><th>Status</th></tr></thead>
      <tbody>
        {rows.map((row) => (
          <tr key={row.application_id}>
            <td>{row.candidate_name}<span className="muted">{row.candidate_email}</span><button className="link-button inline" type="button" onClick={() => onOpenCv(row)}>Open CV</button></td>
            {showJob && <td>{row.job_title}<span className="muted">{row.job_status}</span></td>}
            <td><strong>{row.match_score}%</strong></td>
            <td>{row.skill_match_score}%</td>
            <td><SkillList skills={row.skill_gaps} /></td>
            <td><select value={row.application_status} onChange={(e) => onUpdateStatus(row.application_id, e.target.value)}>{Object.keys(statusColors).map((status) => <option key={status}>{status}</option>)}</select></td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

function Header({ title }) {
  return <header className="page-header"><h1>{title}</h1></header>
}

function ProfilePanel() {
  const { role, authHeader } = useAuth()
  const { data: profile, refresh } = useApi('/api/auth/profile')
  const [message, setMessage] = useState('')
  const [form, setForm] = useState({})

  useEffect(() => {
    if (profile) setForm(profile)
  }, [profile])

  async function save(event) {
    event.preventDefault()
    setMessage('')
    const payload = role === 'RECRUITER'
      ? {
          email: form.email,
          company_name: form.company_name,
          industry: form.industry,
          company_description: form.company_description,
        }
      : {
          email: form.email,
          first_name: form.first_name,
          last_name: form.last_name,
          city: form.city,
          professional_title: form.professional_title,
        }
    try {
      await apiClient.patch('/api/auth/profile', payload, { headers: authHeader() })
      setMessage('Profile updated.')
      refresh()
    } catch (error) {
      setMessage(errorMessage(error))
    }
  }

  async function uploadPicture(event) {
    const file = event.target.files?.[0]
    if (!file) return
    setMessage('')
    const body = new FormData()
    body.append('file', file)
    try {
      await apiClient.post('/api/auth/profile-picture', body, { headers: authHeader() })
      setMessage('Profile picture updated.')
      refresh()
    } catch (error) {
      setMessage(errorMessage(error))
    } finally {
      event.target.value = ''
    }
  }

  if (!profile) return null
  return (
    <section className="panel">
      <h2>Profile</h2>
      <div className="profile-picture-row">
        <div className="profile-picture">
          {profile.profile_picture_url ? (
            <img src={assetUrl(profile.profile_picture_url)} alt="Profile" />
          ) : (
            <span>{profileInitials(profile)}</span>
          )}
        </div>
        <label className="upload-button">
          Profile picture
          <input type="file" accept="image/png,image/jpeg,image/webp" onChange={uploadPicture} />
        </label>
      </div>
      <form className="stack profile-form" onSubmit={save}>
        <label>Email<input value={form.email || ''} onChange={(e) => setForm({ ...form, email: e.target.value })} /></label>
        {role === 'RECRUITER' ? (
          <>
            <label>Company<input value={form.company_name || ''} onChange={(e) => setForm({ ...form, company_name: e.target.value })} /></label>
            <label>Industry<input value={form.industry || ''} onChange={(e) => setForm({ ...form, industry: e.target.value })} /></label>
            <label>Description<textarea value={form.company_description || ''} onChange={(e) => setForm({ ...form, company_description: e.target.value })} /></label>
          </>
        ) : (
          <>
            <div className="two-col">
              <label>First name<input value={form.first_name || ''} onChange={(e) => setForm({ ...form, first_name: e.target.value })} /></label>
              <label>Last name<input value={form.last_name || ''} onChange={(e) => setForm({ ...form, last_name: e.target.value })} /></label>
            </div>
            <label>City<input value={form.city || ''} onChange={(e) => setForm({ ...form, city: e.target.value })} /></label>
            <label>Professional title<input value={form.professional_title || ''} onChange={(e) => setForm({ ...form, professional_title: e.target.value })} /></label>
          </>
        )}
        {message && <p className={message.includes('updated') ? 'success' : 'error'}>{message}</p>}
        <button className="primary icon-text" type="submit"><Save size={18} /> Save profile</button>
      </form>
    </section>
  )
}

function Metric({ label, value }) {
  return <article className="metric"><span>{label}</span><strong>{value}</strong></article>
}

function ScoreBlock({ label, value }) {
  return <div className="score-block"><span>{label}</span><strong>{value}%</strong></div>
}

function SkillList({ title, skills = [] }) {
  return <div className="skills">{title && <h3>{title}</h3>}{skills.length ? skills.map((skill) => <span key={skill}>{skill}</span>) : <p className="muted">None</p>}</div>
}

function DataTable({ rows, columns }) {
  return <table><thead><tr>{columns.map((column) => <th key={column}>{column.replaceAll('_', ' ')}</th>)}</tr></thead><tbody>{rows.map((row) => <tr key={row.application_id}>{columns.map((column) => <td key={column}>{column === 'status' ? <StatusBadge status={row[column]} /> : String(row[column] ?? '')}</td>)}</tr>)}</tbody></table>
}

function StatusBadge({ status }) {
  return <span className="badge" style={{ backgroundColor: statusColors[status] || '#64748b' }}>{status}</span>
}

function StatusChart({ applications }) {
  return <SimplePie data={Object.entries(countStatuses(applications)).map(([name, value]) => ({ name, value }))} />
}

function SimplePie({ data }) {
  if (!data.length) return <p className="muted">No data</p>
  return (
    <ResponsiveContainer width="100%" height={250}>
      <PieChart>
        <Pie data={data} dataKey="value" nameKey="name" outerRadius={78}>
          {data.map((entry) => <Cell key={entry.name} fill={statusColors[entry.name] || '#0f766e'} />)}
        </Pie>
        <Tooltip />
        <Legend iconSize={9} wrapperStyle={{ fontSize: 12, lineHeight: '18px' }} />
      </PieChart>
    </ResponsiveContainer>
  )
}

function SimpleBar({ data }) {
  if (!data.length) return <p className="muted">No data</p>
  const height = Math.min(220, Math.max(150, data.length * 42))
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} layout="vertical" margin={{ top: 4, right: 18, bottom: 4, left: 6 }}>
        <XAxis type="number" allowDecimals={false} tickLine={false} fontSize={12} />
        <YAxis
          type="category"
          dataKey="name"
          width={150}
          tickLine={false}
          interval={0}
          tickFormatter={shortChartLabel}
          fontSize={12}
        />
        <Tooltip formatter={(value) => [value, 'Applications']} />
        <Legend iconSize={9} wrapperStyle={{ fontSize: 12, lineHeight: '18px' }} />
        <Bar dataKey="applications" name="Applications" fill="#2563eb" radius={[0, 5, 5, 0]} barSize={18} />
      </BarChart>
    </ResponsiveContainer>
  )
}

function Message({ loading, error }) {
  if (loading) return <p className="muted">Loading...</p>
  if (error) return <p className="error">{error}</p>
  return null
}

function EmptyState({ title, text }) {
  return (
    <div className="empty-state">
      <strong>{title}</strong>
      <span>{text}</span>
    </div>
  )
}

function ApplicantSummaryList({ rows }) {
  return (
    <div className="compact-list">
      {rows.map((row) => (
        <div className="compact-row" key={row.application_id}>
          <span>
            {row.candidate_name}
            <small>{row.job_title || 'Job listing not specified'}</small>
            <small>{row.application_status}</small>
          </span>
          <strong>{row.match_score}%</strong>
        </div>
      ))}
    </div>
  )
}

function useApi(path) {
  const { authHeader } = useAuth()
  const [state, setState] = useState({ data: null, loading: true, error: '' })
  const load = useCallback(async () => {
    setState((prev) => ({ ...prev, loading: true, error: '' }))
    try {
      const { data } = await apiClient.get(path, { headers: authHeader() })
      setState({ data, loading: false, error: '' })
    } catch (error) {
      setState({ data: null, loading: false, error: errorMessage(error) })
    }
  }, [path, authHeader])
  useEffect(() => { load() }, [load])
  return { ...state, refresh: load }
}

function applicationStats(applications) {
  return {
    total: applications.length,
    interviews: applications.filter((app) => app.status === 'INTERVIEW').length,
    rejected: applications.filter((app) => app.status === 'REJECTED').length,
    accepted: applications.filter((app) => app.status === 'ACCEPTED').length,
    successRate: applications.length
      ? Math.round((applications.filter((app) => app.status === 'ACCEPTED').length / applications.length) * 100)
      : 0,
  }
}

function countStatuses(rows) {
  return rows.reduce((acc, row) => ({ ...acc, [row.status || row.application_status]: (acc[row.status || row.application_status] || 0) + 1 }), {})
}

function isActiveRecruiterJob(job) {
  return job.status !== 'CLOSED' && job.status !== 'DRAFT'
}

function recruiterNextAction(openJobs, applications, pending) {
  if (!openJobs) {
    return {
      title: 'Create your first listing',
      text: 'Publish an open role so candidates can discover it and apply.',
    }
  }
  if (!applications) {
    return {
      title: 'Share open listings',
      text: 'Your jobs are ready. Candidate applications will populate the dashboard.',
    }
  }
  if (pending) {
    return {
      title: `Review ${pending} applicant${pending === 1 ? '' : 's'}`,
      text: 'Open job details to review matches, skill gaps, CVs, and update statuses.',
    }
  }
  return {
    title: 'Keep your pipeline fresh',
    text: 'All current applicants have moved forward. Add or update listings as hiring needs change.',
  }
}

function candidateNextAction(currentResume, recommendedJobs, applications) {
  if (!currentResume) {
    return {
      title: 'Upload your CV',
      text: 'A PDF CV lets the platform extract skills and calculate job match scores.',
    }
  }
  if (recommendedJobs) {
    return {
      title: 'Explore recommended jobs',
      text: 'Open a job, review the details, then calculate the match only when interested.',
    }
  }
  if (applications) {
    return {
      title: 'Track your application progress',
      text: 'Review your latest statuses and keep your CV up to date.',
    }
  }
  return {
    title: 'Check back for new listings',
    text: 'Your CV is ready. New roles will appear as recruiters publish them.',
  }
}

function splitSkills(value) {
  return value.split(',').map((skill) => skill.trim()).filter(Boolean)
}

function formatDate(value) {
  return value ? new Date(value).toLocaleDateString() : ''
}

function formatEnum(value) {
  if (!value) return ''
  return value.toLowerCase().replaceAll('_', '-').replace(/(^|-)(\w)/g, (match) => match.toUpperCase())
}

function shortChartLabel(value) {
  if (!value) return ''
  return value.length > 18 ? `${value.slice(0, 15)}...` : value
}

function assetUrl(path) {
  if (!path) return ''
  if (path.startsWith('http')) return path
  return `${apiClient.defaults.baseURL}${path}`
}

function profileInitials(profile) {
  const name = profile.role === 'RECRUITER'
    ? profile.company_name
    : `${profile.first_name || ''} ${profile.last_name || ''}`.trim()
  return (name || profile.email || 'U').slice(0, 2).toUpperCase()
}

function isExpired(value) {
  if (!value) return false
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  const deadline = new Date(value)
  deadline.setHours(0, 0, 0, 0)
  return deadline < today
}

function isSuccessMessage(message) {
  return ['success', 'deleted'].some((word) => message.toLowerCase().includes(word))
}

function validateRegistrationFields(form) {
  const errors = {}
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim())) {
    errors.email = 'Email incorrect'
  }
  if (form.password.length < 8 || form.password.length > 128) {
    errors.password = 'Password invalid'
  }
  return errors
}

function fieldErrorsFromApi(error) {
  const detail = error?.response?.data?.detail
  if (!Array.isArray(detail)) return {}

  return detail.reduce((errors, item) => {
    const field = item.loc?.at(-1)
    if (field === 'email') {
      return { ...errors, email: 'Email incorrect' }
    }
    if (field === 'password') {
      return { ...errors, password: 'Password invalid' }
    }
    return errors
  }, {})
}

function errorMessage(error) {
  return error?.response?.data?.detail || error.message || 'Request failed'
}

export default App
