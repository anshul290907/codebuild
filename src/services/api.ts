const baseUrl = (
  import.meta.env.VITE_API_BASE_URL ?? ''
).replace(/\/$/, '')

export async function apiRequest<T>(
  path: string,
  init?: RequestInit
): Promise<T> {

  const response = await fetch(`${baseUrl}${path}`, {
    ...init,
    headers: {
      ...(init?.body instanceof FormData
        ? {}
        : { 'Content-Type': 'application/json' }),
      ...init?.headers,
    },
  })

  if (!response.ok) {
    throw new Error(`API request failed (${response.status})`)
  }

  return response.json() as Promise<T>
}

// Build complete backend URLs for generated images
export function apiImageUrl(path: string): string {
  return `${baseUrl}${path}`
}

export const apiConfigured = Boolean(baseUrl)

export async function downloadReportPDF(reportId: string) {
  const response = await fetch(
    `${baseUrl}/api/reports/${encodeURIComponent(reportId)}/pdf`
  )

  if (!response.ok) {
    throw new Error("Unable to download PDF report.")
  }

  const blob = await response.blob()
  const url = window.URL.createObjectURL(blob)

  const link = document.createElement("a")
  link.href = url
  link.download = `GeoPulse_${reportId}.pdf`

  document.body.appendChild(link)
  link.click()

  link.remove()
  setTimeout(() => window.URL.revokeObjectURL(url), 1000)
}