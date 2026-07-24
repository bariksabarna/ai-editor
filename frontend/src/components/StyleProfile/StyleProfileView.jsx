import React from 'react'
import { useStyleProfile } from '../../hooks/useStyleProfile'

export default function StyleProfileView() {
  const { profile, loading } = useStyleProfile()

  if (loading) {
    return (
      <div className="loading-center">
        <div className="spinner"></div>
        <p>Loading editor style profile...</p>
      </div>
    )
  }

  const p = profile || {}
  const longForm = p.long_form || {}
  const shorts = p.shorts || {}
  const titles = p.titles || {}

  return (
    <div>
      <div className="mb-20">
        <h1 className="font-bold text-xl">Style Profile</h1>
        <p className="text-sm text-muted">AI Editor learned preferences & safety bounds</p>
      </div>

      {/* Overview Stats */}
      <div className="card-glass mb-20 flex justify-between items-center text-center">
        <div>
          <span className="text-xl font-bold text-accent">{p.projects_processed || 0}</span>
          <span className="text-xs text-muted block mt-4 uppercase">Projects Edited</span>
        </div>
        <div style={{ width: '1px', height: '30px', background: 'var(--border)' }}></div>
        <div>
          <span className="text-xl font-bold text-success">{Math.round((p.feedback_weight || 0.35) * 100)}%</span>
          <span className="text-xs text-muted block mt-4 uppercase">Feedback Weight</span>
        </div>
        <div style={{ width: '1px', height: '30px', background: 'var(--border)' }}></div>
        <div>
          <span className="text-xl font-bold text-info">{Math.round((p.reference_weight || 0.65) * 100)}%</span>
          <span className="text-xs text-muted block mt-4 uppercase">Reference Weight</span>
        </div>
      </div>

      {/* Preferences Checklist */}
      <div className="flex flex-col gap-16">
        <div className="card">
          <h3 className="section-title">Long-form Video Preferences</h3>
          <div className="flex flex-col gap-8 text-sm">
            <div className="flex justify-between">
              <span className="text-muted">Min Silence Removal:</span>
              <span className="font-semibold">{longForm.min_silence_remove_seconds || 2.0}s</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted">Importance Safety Margin:</span>
              <span className="font-semibold">0.3 – 0.7 (Immutable)</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted">Preserve Uncertain Content:</span>
              <span className="font-semibold text-success">{longForm.preserve_uncertain_content ? 'Yes (Enforced)' : 'No'}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted">Zoom Frequency Target:</span>
              <span className="font-semibold capitalize">{longForm.zoom_frequency_target || 'medium'}</span>
            </div>
          </div>
        </div>

        <div className="card">
          <h3 className="section-title">Shorts Preferences</h3>
          <div className="flex flex-col gap-8 text-sm">
            <div className="flex justify-between">
              <span className="text-muted">Target Duration:</span>
              <span className="font-semibold">{shorts.min_duration_seconds || 30}s – {shorts.max_duration_seconds || 90}s</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted">Crop Strategy:</span>
              <span className="font-semibold capitalize">{shorts.crop_strategy || 'activity_centroid'}</span>
            </div>
          </div>
        </div>

        <div className="card">
          <h3 className="section-title">Metadata & Title Rules</h3>
          <div className="flex flex-col gap-8 text-sm">
            <div className="flex justify-between">
              <span className="text-muted">Title Style:</span>
              <span className="font-semibold capitalize">{titles.style || 'educational'}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted">Avoid Clickbait:</span>
              <span className="font-semibold text-success">{titles.avoid_clickbait ? 'Enforced' : 'Off'}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
