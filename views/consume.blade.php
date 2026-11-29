@extends('layout.default')

@section('title', $__t('Consume'))

@push('pageScripts')
<script src="{{ $U('/js/grocy_uisound.js?v=', true) }}{{ $version }}"></script>
{{-- SQE Area 3a accessibility fix (screen-scoped, additive only: no ids, names, texts or DOM structure changed).
	Adds accessible names / states to elements that the shared layout and components render on this screen.
	The permanent fix in layout/default.blade.php and the components is proposed in docs/sqe/area3/usability.md. --}}
<script>
	document.addEventListener('DOMContentLoaded', function()
	{
		var setIfMissing = function(el, attr, value)
		{
			if (el && value && !el.hasAttribute(attr))
			{
				el.setAttribute(attr, value);
			}
		};

		// label (WCAG 1.3.1, 4.1.2): the visible combobox inputs created by bootstrap-combobox have no label
		setIfMissing(document.getElementById('product_id_text_input'), 'aria-label', {!! json_encode($__t('Product')) !!});
		setIfMissing(document.getElementById('recipe_id_text_input'), 'aria-label', {!! json_encode($__t('Recipe')) !!});

		// image-alt (1.1.1) + link-name (2.4.4): logo home link
		setIfMissing(document.querySelector('#mainNav .navbar-brand img'), 'alt', 'Grocy');

		// link-name (2.4.4, 4.1.2): icon-only links get the name of their tooltip / hidden mobile caption
		document.querySelectorAll('#mainNav a.dropdown-toggle, .card a.btn').forEach(function(a)
		{
			if (a.innerText.trim() === '')
			{
				setIfMissing(a, 'aria-label', a.getAttribute('data-original-title') || a.getAttribute('title') || a.textContent.trim());
			}
		});

		// list (1.3.1): purely decorative dividers inside the sidebar <ul>
		document.querySelectorAll('#mainNav .navbar-sidenav > .nav-item-divider').forEach(function(d)
		{
			d.setAttribute('aria-hidden', 'true');
		});

		// Features the user has no permission for are only greyed out: expose the inactive state and take them
		// out of the Tab order (4.1.2, 2.1.1). Inactive components are exempt from 1.4.3 contrast.
		document.querySelectorAll('#mainNav .not-allowed > a, #mainNav a.not-allowed').forEach(function(a)
		{
			a.setAttribute('aria-disabled', 'true');
			a.setAttribute('tabindex', '-1');
		});

		// heading order (1.3.1): page title = level 1 (markup below), product card name = 2, "Price history" = 3;
		// while no product is picked the empty name heading is hidden from assistive tech and
		// "Price history" moves up to level 2, so the outline never skips a level
		var productName = document.getElementById('productcard-product-name');
		var nameHeading = productName ? productName.closest('h3') : null;
		if (nameHeading)
		{
			var subHeadings = nameHeading.closest('.card').querySelectorAll('h5');
			nameHeading.setAttribute('aria-level', '2');
			var syncEmpty = function()
			{
				var empty = nameHeading.textContent.trim() === '';
				if (empty)
				{
					nameHeading.setAttribute('aria-hidden', 'true');
				}
				else
				{
					nameHeading.removeAttribute('aria-hidden');
				}
				subHeadings.forEach(function(h)
				{
					h.setAttribute('aria-level', empty ? '2' : '3');
				});
			};
			syncEmpty();
			new MutationObserver(syncEmpty).observe(nameHeading, { childList: true, subtree: true, characterData: true });
		}
	});
</script>
@endpush

@push('pageStyles')
{{-- SQE Area 3a: color-contrast (WCAG 1.4.3) - white on Bootstrap #28a745 is 3.13:1; #1e7e34 gives 5.14:1 --}}
<style>
	#consume-form #save-consume-button {
		background-color: #1e7e34;
		border-color: #1c7430;
	}

	#consume-form #save-consume-button:hover,
	#consume-form #save-consume-button:focus {
		background-color: #19692c;
		border-color: #155724;
	}

	/* D-UX-05: Bootstrap reserves 36px for a validation icon that Grocy does not show, leaving a 3px text box at 1366px */
	#consume-form.was-validated #display_amount {
		padding-right: 0.75rem !important;
	}

	/* product card text buttons: #6c757d on #f7f7f7 is 4.38:1; #5a6268 gives 5.80:1 */
	#productcard-product-journal-button:not(:hover):not(:focus),
	#productcard-product-stock-button:not(:hover):not(:focus) {
		color: #5a6268;
		border-color: #5a6268;
	}
</style>
@endpush

@section('content')
<script>
	Grocy.QuantityUnits = {!! json_encode($quantityUnits) !!};
	Grocy.QuantityUnitConversionsResolved = {!! json_encode($quantityUnitConversionsResolved) !!};
	Grocy.DefaultMinAmount = '{{$DEFAULT_MIN_AMOUNT}}';
</script>

<div class="row"
	role="main">
	<div class="col-12 col-md-6 col-xl-4 pb-3">
		<div class="title-related-links">
			<h2 class="title"
				aria-level="1">@yield('title')</h2>
			<button class="btn btn-outline-dark d-md-none mt-2 float-right order-1 order-md-3 hide-when-embedded"
				type="button"
				data-toggle="collapse"
				data-target="#related-links"
				aria-label="{{ $__t('More options') }}">
				<i class="fa-solid fa-ellipsis-v"></i>
			</button>
			<div class="related-links collapse d-md-flex order-2 width-xs-sm-100"
				id="related-links">
				@if(!$embedded)
				<button id="scan-mode-button"
					class="btn @if(boolval($userSettings['scan_mode_consume_enabled'])) btn-success @else btn-danger @endif m-1 mt-md-0 mb-md-0 float-right"
					data-toggle="tooltip"
					title="{{ $__t('When enabled, after changing/scanning a product and if all fields could be automatically populated (by product and/or barcode defaults), the transaction is automatically submitted') }}">{{ $__t('Scan mode') }} <span id="scan-mode-status">@if(boolval($userSettings['scan_mode_consume_enabled'])) {{ $__t('on') }} @else {{ $__t('off') }} @endif</span></button>
				<input id="scan-mode"
					type="checkbox"
					class="d-none user-setting-control"
					data-setting-key="scan_mode_consume_enabled"
					@if(boolval($userSettings['scan_mode_consume_enabled']))
					checked
					@endif>
				@else
				<script>
					Grocy.UserSettings.scan_mode_consume_enabled = false;
				</script>
				@endif
			</div>
		</div>

		<hr class="my-2">

		<form id="consume-form"
			novalidate>

			@include('components.productpicker', array(
			'products' => $products,
			'barcodes' => $barcodes,
			'nextInputSelector' => '#amount',
			'disallowAddProductWorkflows' => true
			))

			<div id="consume-exact-amount-group"
				class="form-group d-none">
				<div class="custom-control custom-checkbox">
					<input class="form-check-input custom-control-input"
						type="checkbox"
						id="consume-exact-amount"
						name="consume-exact-amount"
						value="1">
					<label class="form-check-label custom-control-label"
						for="consume-exact-amount">{{ $__t('Consume exact amount') }}
					</label>
				</div>
			</div>

			@include('components.productamountpicker', array(
			'value' => 1,
			'additionalHtmlContextHelp' => '<div id="tare-weight-handling-info"
				class="text-info font-italic d-none">' . $__t('Tare weight handling enabled - please weigh the whole container, the amount to be posted will be automatically calculcated') . '</div>'
			))

			<div class="form-group @if(!GROCY_FEATURE_FLAG_STOCK_LOCATION_TRACKING) d-none @endif">
				<label for="location_id">{{ $__t('Location') }}</label>
				<select required
					class="custom-control custom-select location-combobox"
					id="location_id"
					name="location_id">
					<option></option>
					@foreach($locations as $location)
					<option value="{{ $location->id }}">{{ $location->name }}</option>
					@endforeach
				</select>
				<div class="invalid-feedback">{{ $__t('A location is required') }}</div>
			</div>

			<div class="form-group">
				<div class="custom-control custom-checkbox">
					<input class="form-check-input custom-control-input"
						type="checkbox"
						id="spoiled"
						name="spoiled"
						value="1">
					<label class="form-check-label custom-control-label"
						for="spoiled">{{ $__t('Spoiled') }}
					</label>
				</div>
			</div>

			<div class="form-group">
				<div class="custom-control custom-checkbox">
					<input class="form-check-input custom-control-input"
						type="checkbox"
						id="use_specific_stock_entry"
						name="use_specific_stock_entry"
						value="1">
					<label class="form-check-label custom-control-label"
						for="use_specific_stock_entry">{{ $__t('Use a specific stock item') }}
						&nbsp;<i class="fa-solid fa-question-circle text-muted"
							data-toggle="tooltip"
							data-trigger="hover click"
							title="{{ $__t('The first item in this list would be picked by the default rule consume rule (Opened first, then first due first, then first in first out)') }}"></i>
					</label>
				</div>
				<select disabled
					class="custom-control custom-select mt-2"
					id="specific_stock_entry"
					name="specific_stock_entry"
					aria-label="{{ $__t('Use a specific stock item') }}">
					<option></option>
				</select>
			</div>

			@if (GROCY_FEATURE_FLAG_RECIPES)
			@include('components.recipepicker', array(
			'recipes' => $recipes,
			'isRequired' => false,
			'hint' => $__t('This is for statistical purposes only')
			))
			@endif

			<button id="save-consume-button"
				class="btn btn-success">{{ $__t('OK') }}</button>

			@if(GROCY_FEATURE_FLAG_STOCK_PRODUCT_OPENED_TRACKING)
			<button id="save-mark-as-open-button"
				class="btn btn-secondary permission-STOCK_OPEN">{{ $__t('Mark as opened') }}</button>
			@endif

		</form>
	</div>

	<div class="col-12 col-md-6 col-xl-4 hide-when-embedded">
		@include('components.productcard')
	</div>
</div>
@stop
