import type { MetadataRoute } from 'next'
import { SITE } from '@/lib/site'

export const dynamic = 'force-static'
export default (): MetadataRoute.Sitemap => ['', 'features/', 'practice/', 'privacy/', 'download/', 'setup/', 'questions/', 'whats-new/'].map(path => ({ url: `${SITE}/${path}` }))
