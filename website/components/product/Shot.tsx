/** A picture of the real app. The frame keeps its shape before the picture arrives. */
export const Shot = ({ name, alt, className = '', eager }: { name: string; alt: string; className?: string; eager?: boolean }) => (
  <div className={`overflow-hidden rounded-[18px] border border-line bg-panel shadow-[0_30px_60px_-36px_rgb(26_22_19/0.45)] ${className}`}>
    {/* eslint-disable-next-line @next/next/no-img-element */}
    <img src={`/screens/${name}.webp`} alt={alt} width={1640} height={1140} loading={eager ? 'eager' : 'lazy'} decoding="async" className="block h-auto w-full" />
  </div>
)
