import React from 'react'
import { BrowserRouter, Routes, Route } from 'react-router-dom'
import Layout from './components/Layout/Layout'
import Dashboard from './components/Dashboard/Dashboard'
import ProcessingView from './components/Processing/ProcessingView'
import ReviewView from './components/Review/ReviewView'
import FeedbackView from './components/Feedback/FeedbackView'
import StyleProfileView from './components/StyleProfile/StyleProfileView'
import AuthGate from './components/Auth/AuthGate'

export default function App() {
  return (
    <AuthGate>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Layout />}>
            <Route index element={<Dashboard />} />
            <Route path="project/:id" element={<ProcessingView />} />
            <Route path="review/:id" element={<ReviewView />} />
            <Route path="feedback/:id" element={<FeedbackView />} />
            <Route path="profile" element={<StyleProfileView />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthGate>
  )
}
