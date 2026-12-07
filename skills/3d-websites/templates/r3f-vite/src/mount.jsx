import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import App from './App.jsx'

// Render the R3F island into one element and return an unmount function.
export function mount(element, props) {
  const root = createRoot(element)
  root.render(
    <StrictMode>
      <App {...props} />
    </StrictMode>,
  )
  return () => root.unmount()
}
