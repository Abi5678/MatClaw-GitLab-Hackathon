function r = static_check(filepath)
%STATIC_CHECK  Quick static metrics for MatClaw code_reviewer skill.
%
%   r = static_check(filepath)
%
%   Returns a struct with basic code-quality metrics that don't require
%   running the code.  LLM-powered analysis happens in Python logic.py.

r.line_count    = 0;
r.has_try_catch = 0;
r.magic_numbers = 0;
r.todo_count    = 0;
r.function_count = 0;
r.comment_ratio  = 0.0;
r.error_msg      = '';

try
    src = fileread(filepath);
catch me
    r.error_msg = ['Cannot read file: ' me.message];
    return
end

lines = strsplit(src, newline);
r.line_count = numel(lines);

% Count comment lines (start with %)
comment_lines = sum(~cellfun(@isempty, regexp(lines, '^\s*%')));
if r.line_count > 0
    r.comment_ratio = comment_lines / r.line_count;
end

% try/catch presence
r.has_try_catch = double(~isempty(strfind(src, 'try')));

% Magic numbers: standalone numeric literals >= 3 digits not in comments
non_comment = lines(cellfun(@isempty, regexp(lines, '^\s*%')));
magic_hits = cellfun(@(l) ~isempty(regexp(l, '(?<![.\w])\d{3,}(?![.\w])', 'once')), non_comment);
r.magic_numbers = sum(magic_hits);

% TODO / FIXME markers
r.todo_count = sum(~cellfun(@isempty, regexpi(lines, '(TODO|FIXME|HACK|XXX)')));

% Function definitions
r.function_count = sum(~cellfun(@isempty, regexp(lines, '^\s*function\b')));

end
