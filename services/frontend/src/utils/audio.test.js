import test from 'node:test'
import assert from 'node:assert/strict'
import { audioUrl, savedLanguage } from './audio.js'
import { exhibitIdentifier } from './qr.js'

test('API audio paths remain same-origin and stable across renders', () => {
  for (const path of ['output/UH1-BELL/en.mp3', '/output/UH1-BELL/en.mp3', '//output/UH1-BELL/en.mp3']) {
    assert.equal(audioUrl(path), '/output/UH1-BELL/en.mp3')
    assert.equal(new URL(audioUrl(path), 'http://localhost:5173').host, 'localhost:5173')
  }
  assert.equal(audioUrl(undefined), undefined)
})

test('saved language aliases and unsupported values are normalized', () => {
  const supported = [{ code: 'en' }, { code: 'vi' }, { code: 'zh' }]
  assert.equal(savedLanguage('zh-CN', supported), 'zh')
  assert.equal(savedLanguage(' vi ', supported), 'vi')
  assert.equal(savedLanguage('unknown', supported), 'en')
})

test('exhibit QR URLs load the exhibit instead of reading the URL aloud', () => {
  assert.equal(exhibitIdentifier('https://museum.example/exhibit/UH1-BELL'), 'UH1-BELL')
  assert.equal(exhibitIdentifier('https://museum.example/scan?id=EX-01'), 'EX-01')
  assert.equal(exhibitIdentifier('ex-01'), 'EX-01')
  assert.equal(exhibitIdentifier('UH1-BELL', [{ code: 'UH1-BELL' }]), 'UH1-BELL')
  assert.equal(exhibitIdentifier('Nội dung thuyết minh tự do'), null)
})
