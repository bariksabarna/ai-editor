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

  const output = project.output || {}
  const videoUrl = output.edited_video_url || '#'
  const zipUrl = output.output_zip_url || '#'
  const shorts = output.shorts || []
  const metadata = output.metadata || {
    titles: [
      'Building an AI Editor with Local Qwen LLM',
      'How I Automated My Video Editing Pipeline',
      'Personal AI Video Intelligence Project'
    ],
    description: 'In this video, I demonstrate the V2 Multimodal AI Video Editor running locally on Colab.',
    hashtags: ['#AI', '#VideoEditing', '#Python', '#Qwen', '#MachineLearning'],
    chapters: ['00:00 Introduction', '03:15 Multimodal Visual Analysis', '12:40 Local LLM Reasoning', '25:10 Final Package']
  }
  const decisions = output.sample_decisions || []

  // Helper to render streamable Google Drive Preview iframe or link
  const isDrivePreview = videoUrl.includes('drive.google.com')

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
          ★ Rate & Calibrate AI
        </button>
      </div>

      {/* Navigation Tabs */}
      <div className="tabs">
        <button className={`tab ${activeTab === 'video' ? 'active' : ''}`} onClick={() => setActiveTab('video')}>
          🎥 Video Preview
        </button>
        <button className={`tab ${activeTab === 'shorts' ? 'active' : ''}`} onClick={() => setActiveTab('shorts')}>
          📱 Shorts ({shorts.length})
        </button>
        <button className={`tab ${activeTab === 'metadata' ? 'active' : ''}`} onClick={() => setActiveTab('metadata')}>
          📝 SEO Metadata
        </button>
        <button className={`tab ${activeTab === 'report' ? 'active' : ''}`} onClick={() => setActiveTab('report')}>
          📊 AI Edit Reasoning ({decisions.length})
        </button>
      </div>

      {/* TAB 1: VIDEO PREVIEW */}
      {activeTab === 'video' && (
        <div>
          <div className="card mb-16 p-0 overflow-hidden" style={{ minHeight: '320px', background: '#000' }}>
            {isDrivePreview ? (
              <iframe
                src={videoUrl}
                width="100%"
                height="360"
                allow="autoplay"
                style={{ border: 0 }}
                title="Edited Video Preview"
              ></iframe>
            ) : (
              <div className="flex flex-col items-center justify-center p-32 text-center">
                <div style={{ fontSize: '3rem' }}>▶</div>
                <p className="font-semibold mt-8 text-sm">Edited Video Stream Ready</p>
                <a href={videoUrl} target="_blank" rel="noopener noreferrer" className="btn btn-secondary text-xs mt-12">
                  ↗ Open Video Stream
                </a>
              </div>
            )}
          </div>

          <div className="card mb-16">
            <h3 className="section-title">Edit Summary</h3>
            <div className="flex justify-between items-center mb-8 text-sm">
              <span className="text-muted">Status:</span>
              <span className="badge badge-success text-xs">Completed</span>
            </div>
            <div className="flex justify-between items-center mb-8 text-sm">
              <span className="text-muted">Reasoning Engine:</span>
              <span className="font-semibold text-accent">Qwen Local LLM (Multimodal)</span>
            </div>
            <div className="flex justify-between items-center text-sm">
              <span className="text-muted">Shorts Extracted:</span>
              <span className="font-semibold">{shorts.length} vertical candidates</span>
            </div>
          </div>

          <a href={zipUrl} target="_blank" rel="noopener noreferrer" className="btn btn-primary btn-full text-center">
            📥 Download Full ZIP Package (.zip)
          </a>
        </div>
      )}

      {/* TAB 2: SHORTS */}
      {activeTab === 'shorts' && (
        <div className="flex flex-col gap-12">
          {shorts.length === 0 ? (
            <div className="card text-center p-24 text-muted">
              No Shorts extracted for this video.
            </div>
          ) : (
            shorts.map((short, idx) => (
              <div key={idx} className="card flex items-center justify-between">
                <div>
                  <span className="badge badge-info text-xs mb-4">
                    9:16 Vertical • Score: {short.composite_score || 0.85}
                  </span>
                  <h4 className="font-semibold text-sm">{short.title || `Short #${idx + 1}`}</h4>
                  <span className="text-xs text-muted block mt-2">
                    Duration: {short.duration_sec || 45}s ({short.start_sec || 0}s - {short.end_sec || 45}s)
                  </span>
                </div>
                <a
                  href={short.file_path || zipUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="btn btn-secondary text-xs"
                >
                  📥 Download
                </a>
              </div>
            ))
          )}
        </div>
      )}

      {/* TAB 3: METADATA */}
      {activeTab === 'metadata' && (
        <div className="flex flex-col gap-16">
          <div className="card">
            <h3 className="section-title">Suggested YouTube Titles</h3>
            {(metadata.titles || []).map((t, idx) => (
              <div key={idx} className="p-8 mb-8 card bg-card-hover text-sm font-semibold flex items-center gap-8">
                <span className="text-accent font-bold">#{idx + 1}</span> {t}
              </div>
            ))}
          </div>

          <div className="card">
            <h3 className="section-title">Description</h3>
            <p className="text-sm text-secondary whitespace-pre-line">{metadata.description}</p>
          </div>

          <div className="card">
            <h3 className="section-title">Hashtags</h3>
            <div className="flex flex-wrap gap-6">
              {(metadata.hashtags || []).map((tag, idx) => (
                <span key={idx} className="badge badge-pending text-xs">{tag}</span>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* TAB 4: AI EDIT REASONING REPORT */}
      {activeTab === 'report' && (
        <div className="card">
          <h3 className="section-title">Multimodal AI Edit Decisions</h3>
          <div className="flex flex-col gap-12">
            {decisions.map((dec, idx) => (
              <div key={idx} className="p-12 card bg-card-hover">
                <div className="flex justify-between items-center mb-6">
                  <span className="font-mono text-xs font-semibold text-accent">
                    [{dec.start_sec || 0}s - {dec.end_sec || 0}s]
                  </span>
                  <span className={`badge ${dec.action === 'remove' ? 'badge-error' : dec.action === 'zoom' ? 'badge-info' : dec.action === 'speed_up' ? 'badge-warning' : 'badge-success'} text-xs uppercase`}>
                    {dec.action}
                  </span>
                </div>
                <p className="text-xs text-secondary mb-4 font-medium">
                  <strong>Reason:</strong> {dec.reason || 'AI style pattern match.'}
                </p>
                {dec.confidence && (
                  <span className="text-xs text-muted block">
                    Confidence: {Math.round(dec.confidence * 100)}%
                  </span>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
