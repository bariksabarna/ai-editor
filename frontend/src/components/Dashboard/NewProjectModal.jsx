import React, { useState } from 'react'

export default function NewProjectModal({ isOpen, onClose, onCreate }) {
  const [name, setName] = useState('')
  const [drivePath, setDrivePath] = useState('')
  const [submitting, setSubmitting] = useState(false)

  if (!isOpen) return null

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!name.trim()) return

    setSubmitting(true)

    try {
      const rawPath = drivePath.trim()

      let fileId = rawPath

      const match = rawPath.match(/\/file\/d\/([^/]+)/)

      if (match) {
        fileId = match[1]
      }

      const paths = fileId ? [fileId] : []

      await onCreate(name.trim(), paths)

      setName('')
      setDrivePath('')
      onClose()
    } catch (err) {
      alert('Failed to create project: ' + err.message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div style={{
      position: 'fixed',
      top: 0,
      left: 0,
      right: 0,
      bottom: 0,
      backgroundColor: 'rgba(0,0,0,0.75)',
      backdropFilter: 'blur(8px)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      zIndex: 100,
      padding: '20px'
    }}>
      <div className="card-glass" style={{ width: '100%', maxWidth: '440px' }}>
        <h2 className="font-bold text-lg mb-16">
          Create New Project
        </h2>

        <form onSubmit={handleSubmit}>
          <div className="field">
            <label className="label">
              Project Title
            </label>

            <input
              type="text"
              className="input"
              placeholder="e.g. Building FastAPI Chatbot"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
            />
          </div>

          <div className="field">
            <label className="label">
              Google Drive Video Link (Optional)
            </label>

            <input
              type="text"
              className="input"
              placeholder="Paste Google Drive sharing link"
              value={drivePath}
              onChange={(e) => setDrivePath(e.target.value)}
            />

            <span className="text-xs text-muted mt-4 block">
              Upload the video to your AI Editor input folder, then paste its Google Drive sharing link here.
            </span>
          </div>

          <div className="flex gap-12 mt-20">
            <button
              type="button"
              className="btn btn-secondary flex-1"
              onClick={onClose}
              disabled={submitting}
            >
              Cancel
            </button>

            <button
              type="submit"
              className="btn btn-primary flex-1"
              disabled={submitting || !name.trim()}
            >
              {submitting ? 'Creating...' : '🚀 Start Pipeline'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
