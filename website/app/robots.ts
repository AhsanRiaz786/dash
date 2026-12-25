import type { MetadataRoute } from 'next'
import { SITE } from '@/lib/site'

export const dynamic = 'force-static'
export default (): MetadataRoute.Robots => ({ rules: { userAgent: '*', allow: '/', disallow: '/components/' }, sitemap: `${SITE}/sitemap.xml` })
