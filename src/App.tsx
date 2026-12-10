import HeaderBar from './components/common/HeaderBar';
import MainBody from './components/common/MainBody';

export default function App() {

  return (
    <>
      <HeaderBar links={[
        { text: 'GitHub', link: 'https://github.com/L1ghtRay/BazaarPricesTracker'},
        { text: 'bruh', link: 'https://github.com/L1ghtRay/BazaarPricesTracker'},
      ]}/>
      <MainBody>
        <p className="text-slate-400">Hello</p>
      </MainBody>
    </>
  )
}
