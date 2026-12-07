import { lazy, Suspense } from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import Profile from './pages/Profile'
import { ThemeProvider } from './context/ThemeContext'

// The profile page is the landing route, so it ships in the main bundle.
// Other pages (charts, story viewer, ...) load on demand.
const Feed = lazy(() => import('./pages/Feed'))
const Stories = lazy(() => import('./pages/Stories'))
const StoryInsights = lazy(() => import('./pages/StoryInsights'))
const Settings = lazy(() => import('./pages/Settings'))
const Search = lazy(() => import('./pages/Search'))
const Activity = lazy(() => import('./pages/Activity'))
const StoriesArchive = lazy(() => import('./pages/StoriesArchive'))

function App() {
  return (
    <ThemeProvider>
      <div className="app-shell min-h-screen">
      {/* <div className="p-2">
        <ProfileSwitcher />
      </div> */}
        <Suspense fallback={null}>
        <Routes>
        <Route path="/feed" element={<Feed />} />
        <Route path="/search" element={<Search />} />
        <Route path="/activity" element={<Activity />} />
        <Route path="/" element={<Profile />} />
        <Route path="/stories" element={<Stories />} />
        <Route path="/insights/story/:id" element={<StoryInsights />} />
        <Route path="/settings" element={<Settings />} />
        <Route path="/archive/stories" element={<StoriesArchive />} />
        <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
        </Suspense>
      </div>
    </ThemeProvider>
  )
}

export default App
