import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useProjects } from '../../hooks/useProjects'
import NewProjectModal from './NewProjectModal'
import { STATUS_BADGE_CLASS, STATUS_LABELS } from '../../utils/constants'

export default function Dashboard() {
  const { projects, loading, createProject, deleteProject } = useProjects()
  const [isModalOpen, setIsModalOpen] = useState(false)
  const navigate = useNavigate()

  const handleProjectClick = (proj) => {
    if (proj.status === 'completed') {
      navigate(`/review/${proj.id}`)
    } else {
      navigate(`/project/${proj.id}`)
    }
  }

  const handleDelete = async (e, id) => {
    e.stopPropagation()
    if (confirm('Are you sure you want to delete this project?')) {
      await deleteProject(id)
    }
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-20">
        <div>
          <h1 className="font-bold text-xl">Projects</h1>
          <p className="text-sm text-muted">Overnight automated editing dashboard</p>
        </div>
        <button className="btn btn-primary" onClick={() => setIsModalOpen(true)}>
          <span>+</span> New Project
        </button>
      </div>

      {loading ? (
        <div className="loading-center">
          <div className="spinner"></div>
          <p>Loading projects...</p>
        </div>
      ) : projects.length === 0 ? (
        <div className="empty-state card">
          <div style={{ fontSize: '2.5rem', marginBottom: '12px' }}>🎬</div>
          <h2>No Active Projects</h2>
          <p>Upload raw recordings to Google Drive and create your first editing project.</p>
          <button className="btn btn-primary" onClick={() => setIsModalOpen(true)}>
            + Create New Project
          </button>
        </div>
      ) : (
        <div className="flex flex-col gap-12">
          {projects.map((proj) => (
            <div
              key={proj.id}
              className="card flex items-center justify-between"
              style={{ cursor: 'pointer' }}
              onClick={() => handleProjectClick(proj)}
            >
              <div>
                <div className="flex items-center gap-8 mb-4">
                  <h3 className="font-semibold text-md">{proj.name}</h3>
                  <span className={`badge ${STATUS_BADGE_CLASS[proj.status] || 'badge-pending'}`}>
                    {STATUS_LABELS[proj.status] || proj.status}
                  </span>
                </div>

                {proj.status === 'processing' && (
                  <div style={{ width: '200px' }} className="mt-8">
                    <div className="progress-track">
                      <div className="progress-fill" style={{ width: `${Math.round((proj.progress || 0) * 100)}%` }}></div>
                    </div>
                    <span className="text-xs text-muted mt-4 block">
                      Stage: {proj.current_stage || 'initializing'} ({Math.round((proj.progress || 0) * 100)}%)
                    </span>
                  </div>
                )}

                {proj.created_at && (
                  <span className="text-xs text-muted block mt-4">
                    Created: {new Date(proj.created_at.toDate ? proj.created_at.toDate() : proj.created_at).toLocaleDateString()}
                  </span>
                )}
              </div>

              <div className="flex items-center gap-8">
                {proj.status === 'completed' && (
                  <button className="btn btn-secondary text-xs" onClick={() => navigate(`/review/${proj.id}`)}>
                    View Report
                  </button>
                )}
                {proj.status === 'processing' && (
                  <button className="btn btn-secondary text-xs" onClick={() => navigate(`/project/${proj.id}`)}>
                    Progress
                  </button>
                )}
                <button
                  className="btn btn-danger text-xs"
                  style={{ padding: '6px 10px' }}
                  onClick={(e) => handleDelete(e, proj.id)}
                  title="Delete Project"
                >
                  🗑
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      <NewProjectModal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        onCreate={async (name, paths) => {
          const id = await createProject(name, paths)
          navigate(`/project/${id}`)
        }}
      />
    </div>
  )
}
