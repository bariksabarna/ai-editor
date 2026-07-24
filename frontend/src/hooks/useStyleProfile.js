import { useState, useEffect } from 'react'
import { doc, onSnapshot, updateDoc, setDoc, serverTimestamp } from 'firebase/firestore'
import { db } from '../firebase'

export function useStyleProfile() {
  const [profile, setProfile] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    try {
      const profileRef = doc(db, 'style_profile', 'current')
      const unsubscribe = onSnapshot(profileRef, (docSnap) => {
        if (docSnap.exists()) {
          setProfile(docSnap.data())
        } else {
          // Default profile if document doesn't exist yet
          setProfile({
            projects_processed: 0,
            feedback_weight: 0.35,
            reference_weight: 0.65,
            long_form: {
              min_silence_remove_seconds: 2.0,
              importance_keep_threshold: 0.3,
              preserve_uncertain_content: true,
              zoom_frequency_target: 'medium',
              speed_multipliers: { loading: 6.0, repetitive: 3.0, idle: 4.0, slow_typing: 1.5 },
            },
            shorts: { min_duration_seconds: 30, max_duration_seconds: 90, crop_strategy: 'activity_centroid' },
            titles: { style: 'educational', avoid_clickbait: true },
            descriptions: { tone: 'conversational_educational', include_chapters: true },
            hashtags: { count: 20 },
            learning_history: { adjustments: [] },
          })
        }
        setLoading(false)
      })
      return () => unsubscribe()
    } catch (e) {
      console.warn('Style profile error:', e)
      setLoading(false)
    }
  }, [])

  const submitFeedback = async (projectId, rating, text) => {
    try {
      const feedbackRef = doc(db, 'feedback', projectId)
      await setDoc(feedbackRef, {
        project_id: projectId,
        rating: Number(rating),
        feedback_text: text || '',
        status: 'pending',
        created_at: serverTimestamp(),
      })
    } catch (e) {
      console.error('Error submitting feedback:', e)
      throw e
    }
  }

  return { profile, loading, submitFeedback }
}
