import React, { useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useStyleProfile } from '../../hooks/useStyleProfile'
import { useProject } from '../../hooks/useProjects'

export default function FeedbackView() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { project } = useProject(id)
  const { submitFeedback } = useStyleProfile()
  const [rating, setRating] = useState(7)
  const [feedbackText, setFeedbackText] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [submitted, setSubmitted] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setSubmitting(true)
    try {
      await submitFeedback(id, rating, feedbackText)
      setSubmitted(true)
    } catch (err) {
      alert('Failed to submit feedback: ' + err.message)
    } finally {
      setSubmitting(false)
    }
  }

  if (submitted) {
    return (
      <div className="empty-state card">
        <div style={{ fontSize: '3rem' }}>🌟</div>
        <h2>Feedback Submitted!</h2>
        <p className="mt-8 text-sm">
          Your feedback has been saved and queued for the AI style profile learning engine.
        </p>
        <button className="btn btn-primary mt-20" onClick={() => navigate('/profile')}>
          View Style Profile →
        </button>
      </div>
    )
  }

  return (
    <div>
      <div className="flex items-center gap-8 mb-16">
        <button className="btn btn-secondary text-xs" onClick={() => navigate(-1)}>
          ← Back
        </button>
        <h1 className="font-bold text-lg">Rate This Edit</h1>
      </div>

      <div className="card-glass mb-20">
        <p className="text-sm font-semibold mb-4">Project: {project?.name || id}</p>
        <p className="text-xs text-muted">
          Your ratings continuously calibrate the AI safety margins, silence removal thresholds, and zoom rules.
        </p>

        <form onSubmit={handleSubmit} className="mt-20">
          <div className="field">
            <label className="label">Overall Quality Rating (1–10)</label>
            <div className="rating-row">
              {[1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((num) => (
                <button
                  key={num}
                  type="button"
                  className={`rating-btn ${rating === num ? 'active' : ''}`}
                  onClick={() => setRating(num)}
                >
                  {num}
                </button>
              ))}
            </div>
            <span className="text-xs text-accent font-semibold block mt-4 text-center">
              Selected Rating: {rating} / 10
            </span>
          </div>

          <div className="field mt-16">
            <label className="label">Specific Feedback (Optional)</label>
            <textarea
              className="input"
              placeholder="e.g. Cut silence at 08:30 was a bit too aggressive. Short #2 was perfect."
              value={feedbackText}
              onChange={(e) => setFeedbackText(e.target.value)}
            />
          </div>

          <button type="submit" className="btn btn-primary btn-full mt-20" disabled={submitting}>
            {submitting ? 'Submitting...' : '✨ Submit Feedback & Calibrate AI'}
          </button>
        </form>
      </div>
    </div>
  )
}
