import React from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useProject, useProjects } from '../../hooks/useProjects'
import { STAGES, COLAB_URL } from '../../utils/constants'

export default function ProcessingView() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { project, loading } = useProject(id)
  const { resumeProject, deleteProject } = useProjects()

  if (loading) {
    return (
      <div className="loading-center">
        <div className="spinner"></div>
        <p>Loading project status...</p>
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

  const completedStages = project.checkpoint_stages || []
  const isFailed = project.status === 'failed'
  const isCompleted = project.status === 'completed'
  const progressPercent = Math.round((project.progress || 0) * 100)

  const handleResume = async () => {
    try {
      await resumeProject(project.id)
      alert('Resume signal sent. Run the Colab notebook to continue processing.')
    } catch (e) {
      alert('Failed to resume: ' + e.message)
    }
  }

  const handleDelete = async () => {
    if (confirm('Are you sure you want to delete this project?')) {
      await deleteProject(project.id)
      navigate('/')
    }
  }

  if (isCompleted) {
    navigate(`/review/${project.id}`)
    return null
  }

  return (
    <div>
      <div className="flex items-center gap-12 mb-16">
        <button className="btn btn-secondary text-xs" onClick={() => navigate('/')}>
          ← Back
        </button>
        <h1 className="font-bold text-lg">{project.name}</h1>
      </div>

      {/* Processing Banner */}
      <div className={`card-glass mb-20 ${isFailed ? 'border-error' : ''}`}>
        <div className="flex items-center justify-between mb-12">
          <div>
            <span className="text-xs text-muted block uppercase font-semibold">Status</span>
            <span className={`badge ${isFailed ? 'badge-error' : 'badge-info'} text-sm mt-4`}>
              {isFailed ? '⚠️ Processing Failed' : '🔄 Processing in Progress'}
            </span>
          </div>
          <div className="text-right">
            <span className="text-xs text-muted block uppercase font-semibold">Progress</span>
            <span className="text-lg font-bold text-accent">{progressPercent}%</span>
          </div>
        </div>

        <div className="progress-track mb-16">
          <div
            className="progress-fill"
            style={{
              width: `${progressPercent}%`,
              background: isFailed ? 'var(--error)' : undefined
            }}
          ></div>
        </div>

        {isFailed ? (
          <div className="card bg-danger/10 border-danger/30 p-12 text-sm text-error mb-12">
            <strong>Error Details:</strong>
            <p className="mt-4">{project.status_message || 'Pipeline execution halted due to stage failure.'}</p>
          </div>
        ) : (
          <p className="text-xs text-muted">
            Current Stage: <strong className="text-primary">{project.current_stage || 'Initializing'}</strong>
          </p>
        )}
      </div>

      {/* Stage Checkpoint Checklist */}
      <div className="card mb-20">
        <h3 className="section-title">Pipeline Stages & Checkpoints</h3>
        <div className="stage-list">
          {STAGES.map((stage) => {
            const isDone = completedStages.includes(stage.id)
            const isCurrent = project.current_stage === stage.id && !isFailed

            return (
              <div key={stage.id} className="stage-item">
                <div className={`stage-dot ${isDone ? 'done' : isCurrent ? 'active' : 'pending'}`}>
                  {isDone ? '✓' : isCurrent ? '🔄' : '○'}
                </div>
                <div className="flex-1">
                  <span className={`text-sm ${isDone ? 'text-primary font-semibold' : isCurrent ? 'text-accent font-semibold' : 'text-muted'}`}>
                    {stage.label}
                  </span>
                </div>
                {isDone && <span className="badge badge-success text-xs">Checkpoint Saved</span>}
                {isCurrent && <span className="badge badge-info text-xs">Running...</span>}
              </div>
            )
          })}
        </div>
      </div>

      {/* Action Buttons */}
      <div className="flex flex-col gap-12">
        {isFailed ? (
          <>
            <button className="btn btn-primary btn-full" onClick={handleResume}>
              ↩ Resume from Last Checkpoint
            </button>
            <button className="btn btn-danger btn-full" onClick={handleDelete}>
              🗑 Delete Project
            </button>
          </>
        ) : (
          <a
            href={COLAB_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="btn btn-secondary btn-full text-center"
          >
            ↗ Open Colab Worker Notebook
          </a>
        )}
      </div>
    </div>
  )
}
