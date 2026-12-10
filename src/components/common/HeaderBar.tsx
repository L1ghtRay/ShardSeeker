import Logo from '../../assets/common/Logo.svg?react';
import { useRef, useEffect, useState } from 'react';
import { Menu, X } from "lucide-react";

interface NavLinks {
    text: string;
    link: string;
}

interface TopBarProps {
    links?: NavLinks[];
}

export default function HeaderBar({ links = [] }: TopBarProps) {
    const headerRef = useRef<HTMLElement>(null);
    const [open, setOpen] = useState(false);

    useEffect(() => {
        const el = headerRef.current;
        if (!el) return;

        const setHeaderHeight = () => {
            document.documentElement.style.setProperty(
                "--header-height",
                `${el.offsetHeight}px`
            );
        };
        setHeaderHeight();

        const observer = new ResizeObserver(setHeaderHeight);
        observer.observe(el);

        return () => observer.disconnect();
    }, []);

    useEffect(() => {
        if (!open) return;
        
    })

    return (
        <header ref={headerRef} className="w-full fixed right-0 left-0 top-0 z-50 border-b border-gray-800 bg-[#030721]/70 backdrop-blur-md text-slate-50">
            <div className="flex items-center justify-between p-4">
                <div className="flex gap-6 items-center">
                    <button onClick={() => setOpen((x) => !x)}>
                        {open ? <X size={22} /> : <Menu size={22} />}
                    </button>

                    {open && (
                        <nav className="absolute left-0 top-full w-fit min-w-1/8 rounded-br-lg border border-gray-800 border-t-0 border-l-0 bg-[#030721]/70 backdrop-blur-md p-1 shadow-lg">
                            {links.length === 0 ? (
                                <p className="px-3 py-2 text-sm text-slate-400">No links yet</p>
                            ) : (
                                <ul>
                                    {links.map(({ text, link }) => (
                                        <li key={link}>
                                            <a
                                                href={link}
                                                target="_blank"
                                                rel="noopener noreferrer"
                                                onClick={() => setOpen(false)}
                                                className="block rounded px-3 py-2 text-sm hover:bg-white/10"
                                            >
                                                {text}
                                            </a>
                                        </li>
                                    ))}
                                </ul>
                            )}
                        </nav>
                    )}

                    <Logo className="w-7 h-7 text-slate-50" />
                </div>
                
            </div>
        </header>
    );
}