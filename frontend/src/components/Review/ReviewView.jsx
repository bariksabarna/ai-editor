import React, { useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useProject } from '../../hooks/useProjects'

export default function ReviewView() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { project, loading } = useProject(id)
  const [activeTab, setActiveTab] = useState('video')

  if (loading) {
    return (
      <div className="loading-center">
        <div className="spinner"></div>
        <p>Loading project review...</p>
      </div>
    )
  }

  if (!project) {
    return (
      <div className="empty-state card">
        <h2>Project Not Found</h2>
        <button className="btn btn-secondary mt-16" onClick={() => navigate('/')}>
          Return to Dashboard
        </button>
      </div>
    )
  }

  // Fallback demo artifacts if outputs aren't populated from Firestore yet
  const outputData = project.output || {
    edited_video_url: project.video_drive_paths?.[0] || '#',
    duration_original: '1h 22m 10s',
    duration_edited: '45m 17s',
    cut_percentage: '45%',
    removed_count: 127,
    compressed_count: 43,
    zoom_events: 12,
    shorts: [
      { id: 1, title: 'How LLMs decide what to say', duration: '0:47', url: '#' },
      { id: 2, title: 'The prompt that broke Claude', duration: '1:12', url: '#' },
      { id: 3, title: 'One-line fix for hallucinations', duration: '0:34', url: '#' },
    ],
    metadata: {
      titles: [
        'I Built an AI Chatbot With Claude in 45 Minutes',
        'Building a Real AI App: What Nobody Tells You',
        'CS Student Builds AI Tool (Full Walkthrough)',
      ],
      description: 'In this video, I walk through building a full AI chatbot using Claude API from scratch. We set up FastAPI, PostgreSQL, and handle streaming responses cleanly.',
      hashtags: ['#AI', '#BuildWithClaude', '#MachineLearning', '#CStutorial', '#PythonProject', '#FastAPI'],
      chapters: [
        '00:00 Introduction & Overview',
        '02:14 Setting up the API client',
        '08:30 Building the database schema',
        '18:45 Streaming chat completions',
        '32:10 Edge case handling & cleanup',
      ],
    },
    sample_decisions: [
      { time: '00:04:12 - 00:06:33', action: 'REMOVED', reason: 'No speech. Idle screen. Score: 0.04' },
      { time: '00:08:45 - 00:09:10', action: '6x SPEED', reason: 'Compilation / package install detected.' },
      { time: '00:11:22 - 00:11:48', action: 'ZOOM', reason: 'Trigger phrase "look at this" + code centroid.' },
    ],
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-16">
        <div className="flex items-center gap-8">
          <button className="btn btn-secondary text-xs" onClick={() => navigate('/')}>
            ← Back
          </button>
          <h1 className="font-bold text-lg">{project.name}</h1>
        </div>
        <button className="btn btn-primary text-xs" onClick={() => navigate(`/feedback/${project.id}`)}>
          ★ Rate & Feedback
        </button>
      </div>

      {/* Tabs */}
      <div className="tabs">
        <button className={`tab ${activeTab === 'video' ? 'active' : ''}`} onClick={() => setActiveTab('video')}>
          🎥 Video
        </button>
        <button className={`tab ${activeTab === 'shorts' ? 'active' : ''}`} onClick={() => setActiveTab('shorts')}>
          📱 Shorts ({outputData.shorts.length})
        </button>
        <button className={`tab ${activeTab === 'metadata' ? 'active' : ''}`} onClick={() => setActiveTab('metadata')}>
          📝 Metadata
        </button>
        <button className={`tab ${activeTab === 'report' ? 'active' : ''}`} onClick={() => setActiveTab('report')}>
          📊 Report
        </button>
      </div>

      {/* TAB 1: VIDEO */}
      {activeTab === 'video' && (
        <div>
          <div className="card mb-16" style={{ textAlign: 'center', padding: '40px 20px' }}>
            <div style={{ fontSize: '3rem' }}>▶</div>
            <p className="font-semibold mt-8">Edited Video Stream</p>
            <span className="text-xs text-muted">Drive Preview Link Ready</span>
          </div>

          <div className="card mb-16">
            <h3 className="section-title">Editing Summary</h3>
            <div className="flex justify-between items-center mb-8">
              <span className="text-sm text-muted">Original Duration:</span>
              <span className="font-semibold text-sm">{outputData.duration_original}</span>
            </div>
            <div className="flex justify-between items-center mb-8">
              <span className="text-sm text-muted">Edited Duration:</span>
              <span className="font-semibold text-sm text-accent">{outputData.duration_edited} ({outputData.cut_percentage} cut)</span>
            </div>
            <div className="flex justify-between items-center mb-8">
              <span className="text-sm text-muted">Segments Removed:</span>
              <span className="font-semibold text-sm">{outputData.removed_count}</span>
            </div>
            <div className="flex justify-between items-center">
              <span className="text-sm text-muted">Segments Speed-up:</span>
              <span className="font-semibold text-sm">{outputData.compressed_count}</span>
            </div>
          </div>

          <a href={project.output_zip_url || '#'} className="btn btn-primary btn-full text-center">
            📥 Download Full Quality Package (.zip)
          </a>
        </div>
      )}

      {/* TAB 2: SHORTS */}
      {activeTab === 'shorts' && (
        <div className="flex flex-col gap-12">
          {outputData.shorts.map((short) => (
            <div key={short.id} className="card flex items-center justify-between">
              <div>
                <span className="badge badge-info text-xs mb-4">9:16 Vertical • {short.duration}</span>
                <h4 className="font-semibold text-sm">{short.title}</h4>
              </div>
              <a href={short.url} className="btn btn-secondary text-xs">
                ▶ Preview
              </a>
            </div>
          ))}
          <a href="#" className="btn btn-primary btn-full text-center mt-8">
            📥 Download All Shorts
          </a>
        </div>
      )}

      {/* TAB 3: METADATA */}
      {activeTab === 'metadata' && (
        <div className="flex flex-col gap-16">
          <div className="card">
            <h3 className="section-title">Suggested Titles</h3>
            {outputData.metadata.titles.map((title, idx) => (
              <div key={idx} className="p-8 mb-8 card bg-card-hover text-sm font-semibold flex items-center gap-8">
                <span className="text-accent">#{idx + 1}</span> {title}
              </div>
            ))}
          </div>

          <div className="card">
            <h3 className="section-title">Description</h3>
            <p className="text-sm text-secondary whitespace-pre-line">{outputData.metadata.description}</p>
          </div>

          <div className="card">
            <h3 className="section-title">Hashtags</h3>
            <div className="flex flex-wrap gap-6">
              {outputData.metadata.hashtags.map((tag, idx) => (
                <span key={idx} className="badge badge-pending text-xs">{tag}</span>
              ))}
            </div>
          </div>

          <div className="card">
            <h3 className="section-title">Chapters</h3>
            <div className="text-xs font-mono text-secondary flex flex-col gap-4">
              {outputData.metadata.chapters.map((ch, idx) => (
                <div key={idx}>{ch}</div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* TAB 4: EDIT REPORT */}
      {activeTab === 'report' && (
        <div>
          <div className="card mb-16">
            <h3 className="section-title">Sample Edit Decisions</h3>
            <div className="flex flex-col gap-12">
              {outputData.sample_decisions.map((dec, idx) => (
                <div key={idx} className="p-10 card bg-card-hover">
                  <div className="flex justify-between items-center mb-4">
                    <span className="font-mono text-xs font-semibold">{dec.time}</span>
                    <span className={`badge ${dec.action === 'REMOVED' ? 'badge-error' : dec.action === 'ZOOM' ? 'badge-info' : 'badge-warning'} text-xs`}>
                      {dec.action}
                    </span>
                  </div>
                  <p className="text-xs text-muted">{dec.reason}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
