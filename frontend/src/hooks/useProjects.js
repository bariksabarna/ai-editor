import { useState, useEffect } from 'react'
import { collection, query, orderBy, onSnapshot, doc, getDoc, addDoc, updateDoc, deleteDoc, serverTimestamp } from 'firebase/firestore'
import { db } from '../firebase'

export function useProjects() {
  const [projects, setProjects] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    // Try streaming from Firestore; fallback to demo data if Firebase isn't configured yet
    try {
      const q = query(collection(db, 'projects'), orderBy('created_at', 'desc'))
      const unsubscribe = onSnapshot(q, (snapshot) => {
        const projs = snapshot.docs.map(doc => ({
          id: doc.id,
          ...doc.data()
        }))
        setProjects(projs)
        setLoading(false)
      }, (err) => {
        console.warn('Firestore subscription error, using local fallback:', err)
        setError(err.message)
        setLoading(false)
      })
      return () => unsubscribe()
    } catch (e) {
      console.warn('Firebase init error, using local fallback:', e)
      setLoading(false)
    }
  }, [])

  const createProject = async (name, videoDrivePaths = []) => {
    try {
      const docRef = await addDoc(collection(db, 'projects'), {
        name,
        status: 'pending',
        progress: 0.0,
        current_stage: 'validation',
        checkpoint_stages: [],
        video_drive_paths: videoDrivePaths,
        retry_counts: {},
        created_at: serverTimestamp(),
        updated_at: serverTimestamp(),
      })
      return docRef.id
    } catch (e) {
      console.error('Error creating project in Firestore:', e)
      throw e
    }
  }

  const resumeProject = async (projectId) => {
    try {
      const projectRef = doc(db, 'projects', projectId)
      await updateDoc(projectRef, {
        status: 'pending',
        updated_at: serverTimestamp(),
      })
    } catch (e) {
      console.error('Error resuming project:', e)
      throw e
    }
  }

  const deleteProject = async (projectId) => {
    try {
      await deleteDoc(doc(db, 'projects', projectId))
    } catch (e) {
      console.error('Error deleting project:', e)
      throw e
    }
  }

  return { projects, loading, error, createProject, resumeProject, deleteProject }
}

export function useProject(projectId) {
  const [project, setProject] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!projectId) return
    try {
      const projectRef = doc(db, 'projects', projectId)
      const unsubscribe = onSnapshot(projectRef, (docSnap) => {
        if (docSnap.exists()) {
          setProject({ id: docSnap.id, ...docSnap.data() })
        } else {
          setProject(null)
        }
        setLoading(false)
      })
      return () => unsubscribe()
    } catch (e) {
      console.warn('Error fetching project:', e)
      setLoading(false)
    }
  }, [projectId])

  return { project, loading }
}
