import React, { useState } from 'react'

export default function NewProjectModal({ isOpen, onClose, onCreate }) {
  const [name, setName] = useState('')
  const [submitting, setSubmitting] = useState(false)

  if (!isOpen) return null

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!name.trim()) return

    setSubmitting(true)
    try {
      await onCreate(name.trim(), [])
      setName('')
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

        {/* Info banner */}
        <div style={{
          background: 'rgba(99,102,241,0.12)',
          border: '1px solid rgba(99,102,241,0.3)',
          borderRadius: '10px',
          padding: '12px 14px',
          marginBottom: '20px',
          fontSize: '13px',
          color: 'var(--text-muted)',
          lineHeight: '1.6'
        }}>
          📁 Before starting, make sure your screen recording is uploaded to:<br/>
          <code style={{ color: 'var(--accent)', fontSize: '12px' }}>
            MyDrive → ai_editor → input → input_video.mp4
          </code>
        </div>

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
