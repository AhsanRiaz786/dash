import type { MetadataRoute } from 'next'

export const dynamic = 'force-static'
export default (): MetadataRoute.Manifest => ({ name: 'Dash', short_name: 'Dash', description: 'The meeting assistant that stays out of the way.', start_url: '/', display: 'browser', background_color: '#f3f3f4', theme_color: '#17120f', icons: [{ src: '/icon.svg', sizes: 'any', type: 'image/svg+xml' }] })
