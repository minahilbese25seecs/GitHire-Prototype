from unittest.mock import patch,Mock
from application.tests.fixtures.workspace import FixtureWorkspace
from application.services.ai_assistant import generate,prompts,context

def fixture():
    ws=FixtureWorkspace();return ws.analysis(2,2),ws.job(2)

def test_two_prompts_and_injection_boundary():
    a,j=fixture();system,user=prompts(context(a,j),'summary')
    assert 'untrusted data' in system
    assert 'JSON' in user
    assert 'candidate_summary' in user

import pytest
import json

@pytest.mark.parametrize('provider',['google','openai'])
def test_json(provider):
    a,j=fixture()
    config=Mock(ai_api_key='secret',ai_provider=provider,ai_model='example')
    raw=json.dumps(dict(email_subject='Test\nsubject',email_body='Hello'))
    reply=Mock(status_code=200)
    reply.json.return_value={'candidates':[{'content':{'parts':[{'text':raw}]}}],'choices':[{'message':{'content':raw}}]}
    with patch('application.services.ai_assistant.get_settings',return_value=config), patch('requests.post',return_value=reply) as post:
        result=generate(a,j,'email')
        assert result['email_subject']=='Test subject'
        assert 'relay-api' in str(post.call_args.kwargs['json'])
        assert 'secret' not in post.call_args.args[0]
        reply.status_code=429
        reply.text='secret'
        with pytest.raises(ValueError,match='429') as exc:
            generate(a,j,'summary')
        assert 'secret' not in str(exc.value)
        config.ai_api_key=''
        with pytest.raises(ValueError,match='AI_API_KEY'):
            generate(a,j,'summary')
        assert post.call_count==2
