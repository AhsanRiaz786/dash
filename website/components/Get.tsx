'use client'
import { Download, Search } from 'lucide-react'
import { Button } from '@/components/ui/Button'

export const GetDash = ({ children = 'Get Dash' }: { children?: string }) => <Button href="/download/" kind="main" size="large" icon={Download}>{children}</Button>
export const SearchQuestions = () => <Button href="/questions/" icon={Search}>Search the questions</Button>
