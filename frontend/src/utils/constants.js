// Stage display names and ordering for the UI
export const STAGES = [
  { id: 'validation',          label: 'Validation' },
  { id: 'transcription',       label: 'Transcription' },
  { id: 'activity_detection',  label: 'Activity Detection' },
  { id: 'importance_detection',label: 'Importance Detection' },
  { id: 'cut_planning',        label: 'Cut Planning' },
  { id: 'zoom_planning',       label: 'Zoom Planning' },
  { id: 'shorts_detection',    label: 'Shorts Detection' },
  { id: 'metadata_generation', label: 'Metadata Generation' },
  { id: 'rendering',           label: 'Rendering' },
  { id: 'packaging',           label: 'Packaging' },
]

export const STATUS_LABELS = {
  pending:    'Pending',
  processing: 'Processing',
  completed:  'Completed',
  failed:     'Failed',
}

export const STATUS_BADGE_CLASS = {
  pending:    'badge-pending',
  processing: 'badge-info',
  completed:  'badge-success',
  failed:     'badge-error',
}

export const COLAB_URL = 'https://colab.research.google.com'
